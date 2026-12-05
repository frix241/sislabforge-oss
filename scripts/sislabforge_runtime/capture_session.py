#!/usr/bin/env python3
"""Coordinate a finite capture batch started explicitly in the user's desktop."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

import labforge


def select_tasks(report, requested=None):
    tasks = report.get('workflow', {}).get('tasks', [])
    ids = [task.get('id') for task in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError('Hay IDs de actividades duplicados.')
    if requested:
        unknown = set(requested) - set(ids)
        if unknown:
            raise ValueError('Actividades desconocidas: ' + ', '.join(sorted(unknown)))
    selected = [task for task in tasks if not requested or task['id'] in requested]
    if not selected:
        raise ValueError('No hay actividades para capturar.')
    for task in selected:
        key = task.get('id', '')
        if not key or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in key):
            raise ValueError('ID de actividad inválido.')
        if not task.get('capture', True):
            raise ValueError(f'{key}: activa capture para obtener evidencia gráfica.')
        labforge.normalize_steps(task.get('command', ''), task.get('steps'))
    return selected


def reusable(report, task, base):
    """Reuse only complete, signed evidence that still matches the task and profile."""
    path = base / 'evidencias' / (task['id'] + '.json')
    if not path.is_file():
        return False
    try:
        record = labforge.load(path)
        errors, _ = labforge.validate({'workflow': {'tasks': [task]}}, base)
        if errors or record.get('terminal') != 'alacritty' or record.get('prompt') != 'user-fish-config':
            return False
        captures = record.get('captures', [])
        if not captures or not record.get('log'):
            return False
        profile = report.get('workflow', {}).get('capture_profile')
        profile = labforge.resolve(base, profile) if profile else labforge.ROOT / 'assets/terminal/capture.toml'
        if Path(record.get('capture_profile', '')).resolve() != profile.resolve():
            return False
        required = [record['log'], *captures, *task.get('sources', []),
                    *task.get('outputs', []), str(profile.resolve())]
        if task.get('steps'):
            observed = record.get('observed_steps', [])
            steps = labforge.normalize_steps(task['command'], task['steps'])
            if len(observed) != len(steps):
                return False
            for expected, actual in zip(steps, observed):
                if actual.get('command') != expected['command'] or actual.get('exit_code') not in expected['expected_exit_codes']:
                    return False
                if 'interrupt_after' in expected and (not actual.get('interrupt_sent') or actual.get('escalated')):
                    return False
            required.append(str(Path('evidencias/capturas') / (task['id'] + '.steps.json')))
        hashes = record.get('hashes', {})
        if any(rel not in hashes for rel in required):
            return False
        from PIL import Image
        for rel in captures:
            with Image.open(labforge.resolve(base, rel)) as image:
                image.verify()
        return True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def check_desktop():
    for command in ('fish', 'alacritty'):
        if not shutil.which(command):
            raise RuntimeError('Falta instalar: ' + command)
    backend = labforge.capture_backend()
    if backend == 'cosmic':
        records = labforge.desktop_access()
        services = {row['service'] for row in records if row['connected']}
        if not {'Wayland', 'D-Bus'} <= services:
            details = '; '.join(f"{row['service']}: {row.get('error', 'OK')}" for row in records)
            raise RuntimeError('Sin acceso al escritorio. Inicia capture-session desde tu Alacritty normal; '
                               'los procesos del agente heredan su aislamiento. ' + details)
    return backend


def archive_previous(base, task, session_id):
    """Keep old evidence before the capture engine replaces its fixed filenames."""
    key = task['id']
    evidence = base / 'evidencias'
    paths = [evidence / f'{key}.json', evidence / 'logs' / f'{key}.txt']
    paths.append(evidence / 'capturas' / f'{key}.png')
    paths.append(evidence / 'capturas' / f'{key}-compilacion.png')
    paths.extend((evidence / 'capturas').glob(key + '-page*.png'))
    paths.append(evidence / 'capturas' / f'{key}.steps.json')
    for rel in task.get('outputs', []):
        candidate = labforge.resolve(base, rel).resolve()
        if candidate.is_relative_to(evidence.resolve()):
            paths.append(candidate)
    destination = evidence / 'historico/sesiones' / session_id
    for path in set(paths):
        if path.is_file():
            target = destination / path.resolve().relative_to(evidence.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


def run_session(path, requested=None, retry=False, plan=False, check=False, finalize=True):
    path = Path(path).resolve()
    base = path.parent
    report = labforge.load(path)
    tasks = select_tasks(report, requested)
    finalizer = report.get('workflow', {}).get('capture_finalize')
    if finalizer is not None and (not isinstance(finalizer, list) or not finalizer or
                                  any(not isinstance(arg, str) or not arg for arg in finalizer)):
        raise ValueError('workflow.capture_finalize debe ser una lista argv no vacía.')
    actions = [(task, 'capturar' if retry or not reusable(report, task, base) else 'conservar') for task in tasks]
    for task, action in actions:
        print(f"{task['id']}: {action}", flush=True)
    if finalize and finalizer:
        print('Al terminar se ejecutará, desde la práctica: ' + json.dumps(finalizer, ensure_ascii=False), flush=True)
    if plan:
        return {'state': 'plan', 'tasks': {task['id']: action for task, action in actions}}
    # Check access before changing evidence, even for a batch whose screenshots can be reused.
    backend = check_desktop()
    print('Escritorio accesible: ' + backend, flush=True)
    if check:
        return {'state': 'checked', 'backend': backend}
    session_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + uuid.uuid4().hex[:8]
    state = {'id': session_id, 'lab': str(path), 'state': 'running', 'backend': backend,
             'tasks': {}, 'finalize': finalizer if finalize else None}
    status_path = base / 'evidencias' / 'sesiones' / f'{session_id}.json'
    def update():
        labforge.save(status_path, state)
        print('Progreso: ' + str(status_path), flush=True)
    update()
    try:
        for task, action in actions:
            key = task['id']
            if action == 'conservar':
                state['tasks'][key] = 'reused'
                update()
                continue
            state['current_task'] = key
            state['tasks'][key] = 'capturing'
            update()
            archive_previous(base, task, session_id)
            print(f'Capturando {key}. En COSMIC selecciona la ventana SisLabForge y guarda un archivo.', flush=True)
            labforge.run_task(path, key)
            if not reusable(report, task, base):
                raise RuntimeError(f'{key}: el manifiesto o la captura no superó la comprobación.')
            state['tasks'][key] = 'captured'
            update()
        state.pop('current_task', None)
        if finalize and finalizer:
            state['state'] = 'finalizing'
            update()
            log = base / 'evidencias/logs' / f'finalizar-{session_id}.txt'
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open('w') as stream:
                result = subprocess.run(finalizer, cwd=base, stdout=stream, stderr=subprocess.STDOUT,
                                        timeout=600)
            state['finalize_log'] = str(log.relative_to(base))
            if result.returncode:
                raise RuntimeError(f'La actualización del informe falló ({result.returncode}). Revisa {log}')
        state['state'] = 'complete'
        update()
        print('Sesión completada. Revisa los PNG, el entorno exigido y el informe antes de entregar.', flush=True)
        return state
    except (Exception, KeyboardInterrupt) as error:
        state['state'] = 'failed'
        state['error'] = str(error) or 'Interrupción del usuario'
        update()
        print('Las evidencias terminadas se conservan; repite la orden para reanudar.', flush=True)
        raise


def add_arguments(parser):
    parser.add_argument('input', help='lab.json5 de la práctica')
    parser.add_argument('--task', action='append', help='ID seleccionado; se puede repetir')
    parser.add_argument('--retry', action='store_true', help='repetir también capturas vigentes')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--plan', action='store_true', help='mostrar selección sin ejecutar ni capturar')
    group.add_argument('--check', action='store_true', help='comprobar escritorio sin ejecutar ejercicios')
    parser.add_argument('--no-finalize', action='store_true', help='solo capturar, sin actualizar informe')


def dispatch(args):
    run_session(args.input, args.task, retry=args.retry, plan=args.plan,
                check=args.check, finalize=not args.no_finalize)
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    try:
        raise SystemExit(dispatch(parser.parse_args()))
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print('Error: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
