#!/usr/bin/env python3
"""Shared laboratory workflow used by the CLI, TUI and agent skill."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
SECTIONS = [('resueltos', 'SOLUCIÓN DE EJERCICIOS RESUELTOS'),
            ('propuestos', 'SOLUCIÓN DE EJERCICIOS/PROBLEMAS'),
            ('cuestionario', 'SOLUCIÓN DEL CUESTIONARIO'), ('conclusiones', 'CONCLUSIONES')]
REPORT_PROFILES = ('generic', 'lab07-estudiante')
REPORT_LOCALES = ('es', 'en')
GENERIC_SECTIONS = {
    'es': ('Objetivos', 'Metodología', 'Resultados', 'Discusión', 'Conclusiones'),
    'en': ('Objectives', 'Methods', 'Results', 'Discussion', 'Conclusions'),
}
GENERIC_SECTION_IDS = ('objectives', 'methods', 'results', 'discussion', 'conclusions')


def report_sections(profile, locale, sections=None):
    if profile not in REPORT_PROFILES:
        raise ValueError(f'Perfil de informe desconocido / Unknown report profile: {profile}')
    if locale not in REPORT_LOCALES:
        raise ValueError(f'Idioma de informe no admitido / Unsupported report language: {locale}')
    if profile == 'lab07-estudiante':
        if sections is not None or locale != 'es':
            raise ValueError('Usa el perfil generic para cambiar las secciones o el idioma / Use the generic profile for custom sections or English.')
        return SECTIONS
    if sections is None:
        return zip(GENERIC_SECTION_IDS, GENERIC_SECTIONS[locale], strict=True)
    ids = set()
    for key, title in sections:
        if not key or not all(c.isascii() and (c.isalnum() or c in '-_') for c in key) or not title.strip() or key in ids:
            raise ValueError('Secciones: usa identificadores únicos (A-Z, 0-9, -, _) y títulos no vacíos / Sections need unique IDs and nonempty titles.')
        ids.add(key)
    if not ids:
        raise ValueError('El informe necesita al menos una sección / At least one section is required.')
    return sections


def load(path):
    content = Path(path).read_text(encoding='utf-8')
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        try:
            import json5
        except ModuleNotFoundError as error:
            raise RuntimeError('El archivo usa sintaxis JSON5. Instala json5 en tu entorno Python o guarda JSON estándar. Los archivos creados por SisLabForge funcionan sin esa dependencia opcional.') from error
        return json5.loads(content)


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def resolve(base, value):
    p = Path(value)
    return p if p.is_absolute() else base / p


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract(path):
    path = Path(path)
    if path.suffix.lower() == '.pdf':
        return subprocess.run(['pdftotext', '-layout', str(path), '-'], check=True, capture_output=True, text=True).stdout
    if path.suffix.lower() == '.docx':
        from docx import Document
        from docx.oxml.ns import qn
        # XML traversal includes tables and nested cells, without repeating merged cells.
        return '\n'.join(
            ''.join(t.text or '' for t in p.iter(qn('w:t'))) for p in Document(path).element.body.iter(qn('w:p')))
    return path.read_text(encoding='utf-8')


def init_lab(directory, guide=None, language='generic', title=None, *,
             new_only=False, quiet=False, profile='lab07-estudiante', locale='es', sections=None,
             template=None):
    base = Path(directory) if new_only else Path(directory).resolve()
    source = Path(guide).resolve() if guide else None
    layout = report_sections(profile, locale, sections)
    if title is None:
        title = 'New lab' if locale == 'en' else 'Nueva práctica'
    if new_only:
        if os.path.lexists(base):
            raise ValueError(f'Ya existe {base}; elige una carpeta nueva.')
        guide_text = extract(source) if source else None
        base.mkdir(parents=True)
        try:
            path = _populate_lab(base, source, language, title, profile, locale, layout, template, guide_text)
        except Exception:
            shutil.rmtree(base)
            raise
    else:
        path = _populate_lab(base, source, language, title, profile, locale, layout, template)
    if not quiet:
        print(f'Creado: {path}', flush=True)
    return path


def _populate_lab(base, source, language, title, profile, locale, layout, template, guide_text=None):
    path = base / 'lab.json5'
    if path.exists():
        raise ValueError(f'Ya existe {path}; abre ese laboratorio para continuar.')
    for name in ('src', 'evidencias/logs', 'evidencias/capturas', 'evidencias/figuras', 'documentos', 'entrega'):
        (base / name).mkdir(parents=True, exist_ok=True)
    guide_path = None
    if source:
        dest = base / 'documentos' / source.name
        shutil.copy2(source, dest)
        guide_path = str(dest.relative_to(base))
        if guide_text is None:
            guide_text = extract(dest)
        (base / 'documentos/guia.txt').write_text(guide_text, encoding='utf-8')
    report = {
        'meta': {'titulo': title, 'curso': '', 'fecha': '', 'idioma': locale},
        'portada': {'integrantes': [], 'docente': ''},
        'secciones': [{'id': key, 'titulo': label, 'bloques': []} for key, label in layout],
        'referencias': [], 'retroalimentacion': '',
        'workflow': {'language': language, 'guide': guide_path, 'template': template, 'tasks': [], 'coverage': [], 'output_dir': 'entrega'},
    }
    if profile == 'lab07-estudiante':
        report['meta'].update(lab_numero='', periodo='', ciclo='', hora_entrega='')
        report['portada'].update(cui='', grupo='')
    else:
        report['workflow']['report_profile'] = profile
    save(path, report)
    return path


def validate(report, base, final=False, *, path_guard=None):
    errors, warnings = [], []

    def checked_path(value):
        path = resolve(base, value)
        if path_guard is None:
            return path
        try:
            return path_guard(path)
        except ValueError as error:
            errors.append(str(error))
            return None

    meta = report.get('meta', {})
    wf = report.get('workflow', {})
    profile = wf.get('report_profile', 'lab07-estudiante')
    if profile not in REPORT_PROFILES:
        errors.append(f'Perfil de informe desconocido / Unknown report profile: {profile}')
    if profile == 'generic' and meta.get('idioma', 'es') not in REPORT_LOCALES:
        errors.append('El idioma del informe debe ser es o en / Report language must be es or en.')
    required_meta = ('titulo', 'curso', 'fecha') if profile == 'generic' else ('titulo', 'curso', 'lab_numero', 'periodo', 'ciclo', 'fecha')
    for field in required_meta:
        if not meta.get(field):
            (errors if final else warnings).append(f'Información básica pendiente: {field}')
    for field in (('integrantes',) if profile == 'generic' else ('integrantes', 'docente')):
        if not report.get('portada', {}).get(field):
            (errors if final else warnings).append(f'Presentación pendiente: {field}')
    sections = report.get('secciones', [])
    if not sections:
        (errors if final else warnings).append('El informe no contiene secciones.')
    ids = [s.get('id') for s in sections]
    if len(ids) != len(set(ids)):
        errors.append('Los identificadores de sección deben ser únicos.')
    for section in sections:
        if not section.get('bloques'):
            (errors if final else warnings).append(f'Sección sin contenido: {section.get("titulo", "?")}')
        for block in section.get('bloques', []):
            if block.get('tipo') in ('codigo', 'figura') and block.get('path'):
                path = checked_path(block['path'])
                if path is not None and not path.is_file():
                    errors.append(f'Archivo ausente: {block["path"]}')
            if block.get('tipo') == 'tabla':
                n = len(block.get('headers', []))
                if not n or any(len(row) != n for row in block.get('rows', [])):
                    errors.append('Tabla con número de columnas inconsistente.')
    coverage = wf.get('coverage', [])
    if not coverage and (profile != 'generic' or wf.get('guide')):
        (errors if final else warnings).append('Falta la matriz de cobertura de la guía.')
    for item in coverage:
        if item.get('status') != 'done':
            (errors if final else warnings).append(f'Ítem pendiente: {item.get("id", "?")} {item.get("requirement", "")}')
        for artifact in item.get('artifacts', []):
            path = checked_path(artifact)
            if path is not None and not path.is_file():
                errors.append(f'Evidencia ausente: {artifact}')
    if wf.get('guide'):
        path = checked_path(wf['guide'])
        if path is not None and not path.is_file():
            errors.append('No se encuentra la guía declarada.')
    if wf.get('template'):
        path = checked_path(wf['template'])
        if path is not None and not path.is_file():
            errors.append('No se encuentra la plantilla declarada / Report template not found.')
    tasks = wf.get('tasks', [])
    task_ids = [t.get('id', '') for t in tasks]
    if len(task_ids) != len(set(task_ids)):
        errors.append('Los identificadores de actividad deben ser únicos.')
    for task in tasks:
        key = task.get('id', '')
        if final and not task.get('capture', True):
            errors.append(f'Captura real pendiente para la actividad: {key}')
        if not key or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in key):
            errors.append(f'Identificador de actividad inválido: {key!r}')
            continue
        if not task.get('sources'):
            (errors if final else warnings).append(f'Declara las fuentes de la actividad para detectar cambios: {key}')
        if not task.get('command'):
            errors.append(f'Actividad sin comando: {key}')
        manifest = checked_path(Path('evidencias') / f'{key}.json')
        if manifest is None:
            continue
        if not manifest.exists():
            (errors if final else warnings).append(f'Sin ejecución registrada: {key}')
        elif path_guard is not None and not manifest.is_file():
            errors.append(f'Manifiesto de evidencia inválido: {key}')
        else:
            ev = json.loads(manifest.read_text())
            if ev.get('capture_compilation', False) != task.get('capture_compilation', False):
                errors.append(f'La captura de compilación cambió después de ejecutar: {key}')
            if ev.get('capture_pages', True) != task.get('capture_pages', True):
                errors.append(f'La paginación cambió después de capturar: {key}')
            if ev.get('steps',[]) != task.get('steps',[]):
                errors.append(f'Los pasos cambiaron después de capturar: {key}')
            if ev.get('command') != task.get('command'):
                errors.append(f'El comando cambió después de capturar: {key}')
            if task.get('capture', True) and ev.get('captures') and (ev.get('terminal') != 'alacritty' or ev.get('prompt') != 'user-fish-config'):
                errors.append(f'Regenera la captura con Alacritty y tu prompt real de fish/Starship: {key}')
            if ev.get('missing'):
                errors.append(f'La ejecución no produjo todos los archivos esperados: {key}')
            if ev.get('exit_code') != 0:
                errors.append(f'La ejecución falló: {key}')
            for rel, sha in ev.get('hashes', {}).items():
                p = checked_path(rel)
                if p is not None and (not p.is_file() or digest(p) != sha):
                    errors.append(f'Evidencia o fuente modificada desde la ejecución: {rel}')
            if task.get('capture', True) and not ev.get('captures'):
                errors.append(f'Falta captura real de terminal: {key}')
    return errors, warnings


def fish_quote(text):
    return "'" + str(text).replace('\\', '\\\\').replace("'", "\\'") + "'"


def capture_options(profile=None):
    """Load legibility overrides only; Alacritty still loads the user's own config."""
    import tomllib
    profile = Path(profile) if profile else ROOT / 'assets/terminal/capture.toml'
    with profile.open('rb') as file:
        data = tomllib.load(file)
    def flatten(value, prefix=''):
        for key, child in value.items():
            path = prefix + '.' + key if prefix else key
            if isinstance(child, dict):
                yield from flatten(child, path)
            else:
                yield path, child
    allowed = {'window.opacity', 'window.blur', 'window.padding.x', 'window.padding.y',
               'window.dimensions.columns', 'window.dimensions.lines', 'font.size',
               'colors.primary.background', 'colors.primary.foreground',
               'colors.primary.dim_foreground', 'colors.primary.bright_foreground'}
    options = []
    for key, value in flatten(data):
        if key not in allowed:
            raise ValueError(f'El perfil de captura no puede sustituir el prompt o shell: {key}')
        options.extend(['-o', key + '=' + json.dumps(value)])
    return options


def normalize_steps(command, steps=None):
    values = steps if steps else [{'command': command, 'expected_exit_codes': [0]}]
    if not isinstance(values, list) or not values:
        raise ValueError('La sesión necesita al menos una orden.')
    result=[]
    for step in values:
        if not isinstance(step, dict) or not isinstance(step.get('command'), str) or not step['command'].strip():
            raise ValueError('Cada paso necesita una orden shell no vacía.')
        allowed=step.get('expected_exit_codes', [0])
        if not isinstance(allowed, list) or not allowed or any(type(code) is not int or not 0<=code<=255 for code in allowed):
            raise ValueError('expected_exit_codes debe contener códigos entre 0 y 255.')
        item = {'command':step['command'],'expected_exit_codes':allowed}
        if 'interrupt_after' in step:
            import math
            delay = step['interrupt_after']
            if type(delay) not in (int, float) or not math.isfinite(delay) or delay <= 0:
                raise ValueError('interrupt_after debe ser un número finito positivo.')
            item['interrupt_after'] = delay
        result.append(item)
    return result


def read_step_results(path, steps):
    records=[]
    if Path(path).is_file():
        for line in Path(path).read_text().splitlines():
            index, code, started, ended=line.split()
            index,code=int(index),int(code)
            if index!=len(records) or index>=len(steps): raise RuntimeError('Registro de pasos inconsistente.')
            records.append({'command':steps[index]['command'],'exit_code':code,
                            'expected_exit_codes':steps[index]['expected_exit_codes'],
                            'duration_seconds':round(max(0,float(ended)-float(started)),3)})
            control = Path(str(path) + f'.{index}.control.json')
            if control.is_file():
                details = load(control)
                if details.get('exit_code') != code:
                    raise RuntimeError('Código de salida inconsistente en la interrupción.')
                records[-1].update(interrupt_sent=details.get('interrupt_sent', False),
                                   interruption=details.get('interruption'), escalated=details.get('escalated', False))
    return records


def capture_runner(command, cwd, log, marker, steps=None, status_path=None, capture_compilation=False):
    # These are the actual shell commands shown and evaluated inside configured fish.
    # A Python coordinator may launch the terminal, but is never disguised as gcc.
    normalized=normalize_steps(command,steps)
    status=Path(status_path) if status_path else Path(marker).with_suffix('.steps')
    lines=[f'cd {fish_quote(cwd)}',
           "printf '\\e[2J\\e[H'", 'set_color normal',
           f'printf "" > {fish_quote(log)}',f'printf "" > {fish_quote(status)}']
    for index,step in enumerate(normalized):
        cmd=fish_quote(step['command'])
        lines += ['fish_prompt','set_color normal',f'printf "%s\\n" {cmd}']
        if steps: lines += [f'printf "%s\\n" {cmd} >> {fish_quote(log)}']
        lines += ['set -l step_started (date +%s.%N)']
        if 'interrupt_after' in step:
            control = Path(str(status) + f'.{index}.control.json')
            helper = Path(__file__).with_name('terminal_step.py')
            lines += [f'{fish_quote(sys.executable)} {fish_quote(helper)} --command {cmd} '
                      f'--log {fish_quote(log)} --control {fish_quote(control)} --after {step["interrupt_after"]}',
                      'set -l step_result $status']
        else:
            lines += [f'begin; eval {cmd}; end 2>&1 | tee -a {fish_quote(log)}',
                      'set -l step_result $pipestatus[1]']
        lines += ['set -l step_ended (date +%s.%N)',
                  f'printf "%s %s %s %s\\n" {index} $step_result $step_started $step_ended >> {fish_quote(status)}',
                  'set_color normal',
                  'if not contains -- $step_result '+' '.join(str(c) for c in step['expected_exit_codes']),
                  f'    printf "%s" $step_result > {fish_quote(marker)}','    return $step_result','end']
        if capture_compilation and index == 0:
            ready, proceed = Path(str(status) + '.compiled'), Path(str(status) + '.continue')
            lines += [f'printf "1" > {fish_quote(ready)}',
                      f'while not test -f {fish_quote(proceed)}; sleep 0.05; end']
    lines += [f'printf "%s" 0 > {fish_quote(marker)}']
    return '\n'.join(lines)+'\n'


def capture_backend():
    desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').upper()
    if 'COSMIC' in desktop:
        if not shutil.which('cosmic-screenshot'):
            raise RuntimeError('COSMIC detectado: instala cosmic-screenshot y su portal de escritorio para capturar Alacritty.')
        return 'cosmic'
    if os.environ.get('HYPRLAND_INSTANCE_SIGNATURE') and shutil.which('hyprctl') and shutil.which('grim'):
        return 'hyprland'
    xvfb = shutil.which('Xvfb')
    local_xvfb = Path.home() / '.local/opt/xvfb/usr/bin/Xvfb'
    if (xvfb or local_xvfb.exists()) and shutil.which('xdotool') and shutil.which('import'):
        return 'xvfb'
    raise RuntimeError('No hay backend de captura compatible con la sesión. COSMIC necesita cosmic-screenshot; no se generará una imagen simulada.')


def cosmic_screenshot(output, timeout=120):
    """Use COSMIC's real portal UI to select the Alacritty window and save pixels unchanged."""
    output=Path(output).resolve()
    with tempfile.TemporaryDirectory(prefix='labforge-cosmic-shot-') as tmp:
        print('COSMIC: selecciona la ventana de Alacritty de SisLabForge y guarda la captura como archivo.',flush=True)
        command=['cosmic-screenshot','--interactive=true','--modal=false','--notify=false','--save-dir',tmp]
        result=subprocess.run(command,capture_output=True,text=True,timeout=timeout)
        if result.returncode:
            raise RuntimeError('COSMIC no pudo tomar la captura mediante su portal: '+(result.stderr or result.stdout)[-1600:])
        candidates=[]
        for line in result.stdout.splitlines():
            path=Path(line.strip())
            if path.is_absolute() and path.is_file() and path.suffix.lower()=='.png':candidates.append(path)
        # The command can also save the selected image in the supplied private directory.
        candidates.extend(p for p in Path(tmp).glob('*.png') if p not in candidates)
        if len(candidates)!=1:
            raise RuntimeError('COSMIC no devolvió una captura PNG inequívoca. Puede haberse cancelado o elegido solo portapapeles; selecciona la ventana y guarda un archivo.')
        from PIL import Image
        with Image.open(candidates[0]) as image:image.verify()
        output.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(candidates[0],output)



def crop_terminal_content(output, padding=14):
    """Crop real terminal pixels to their content, without resizing or redrawing."""
    from PIL import Image, ImageChops
    with Image.open(output) as original:
        image = original.convert('RGB')
        # The opaque Alacritty background is the most frequent pixel color.
        colors = image.getcolors(image.width * image.height)
        count, background = max(colors, key=lambda item: item[0])
        if count < image.width * image.height * 0.25:
            return  # An ambiguous image should be preserved.
        # Restrict to the terminal background area to exclude window decorations.
        difference = ImageChops.difference(image, Image.new('RGB', image.size, background))
        red, green, blue = difference.split()
        distance = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        background_box = distance.point(lambda value: 255 if value == 0 else 0).getbbox()
        if background_box is None:
            return
        pane = distance.crop(background_box)
        content = pane.point(lambda value: 255 if value > 24 else 0).getbbox()
        if content is None:
            return  # Preserve empty captures as evidence too.
        left, top, right, bottom = background_box
        x0, y0, x1, y1 = content
        box = (max(left, left + x0 - padding), max(top, top + y0 - padding),
               min(right, left + x1 + padding), min(bottom, top + y1 + padding))
        original.crop(box).save(output)


def capture_image(output, backend, env, token, timeout, window=None):
    if backend == 'cosmic':
        cosmic_screenshot(output, timeout=max(timeout, 120))
    elif backend == 'xvfb':
        if window is None:
            found = subprocess.run(['xdotool', 'search', '--onlyvisible', '--class', token], env=env,
                                   capture_output=True, text=True, timeout=5, check=True)
            window = found.stdout.strip().splitlines()[-1]
        subprocess.run(['import', '-window', str(window), str(output)], env=env,
                       check=True, capture_output=True, timeout=10)
    else:
        if window is None:
            found = subprocess.run(['hyprctl', 'clients', '-j'], capture_output=True, text=True,
                                   check=True, timeout=5)
            window = next(c for c in json.loads(found.stdout) if c.get('class') == token)
        at, size = window['at'], window['size']
        subprocess.run(['grim', '-g', f'{at[0]},{at[1]} {size[0]}x{size[1]}', str(output)],
                       check=True, capture_output=True, timeout=10)

    crop_terminal_content(output)


def _capture_window(command, output, cwd, timeout=120, profile=None, steps=None, capture_compilation=False):
    """Execute once in configured interactive fish inside an owned Alacritty window."""
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    log = output.with_suffix('.log')
    fish = shutil.which('fish')
    if not fish or not shutil.which('alacritty'):
        raise RuntimeError('Se requieren Alacritty y fish en PATH.')
    backend=capture_backend()
    use_x=backend=='xvfb'
    xvfb=shutil.which('Xvfb') or str(Path.home()/'.local/opt/xvfb/usr/bin/Xvfb')
    token = 'labforge-' + uuid.uuid4().hex[:10]
    processes = []
    with tempfile.TemporaryDirectory(prefix='labforge-capture-') as tmp:
        tmp = Path(tmp)
        marker = tmp / 'exit'
        runner = tmp / 'run.fish'
        status_path = tmp / 'steps.status'
        if capture_compilation and (not steps or len(steps) < 2):
            raise ValueError('La captura de compilación requiere al menos dos pasos.')
        runner.write_text(capture_runner(command, cwd, log, marker, steps=steps, status_path=status_path,
                                         capture_compilation=capture_compilation), encoding='utf-8')
        env = os.environ.copy()
        server = None
        with (tmp / 'display.log').open('w') as diagnostics:
            try:
                if use_x:
                    # -displayfd allocates a free display; never remove another session's lock.
                    read_fd, write_fd = os.pipe()
                    try:
                        server = subprocess.Popen([xvfb, '-displayfd', str(write_fd), '-screen', '0', '1500x1000x24', '-nolisten', 'tcp'],
                                                  pass_fds=(write_fd,), stdout=diagnostics, stderr=diagnostics)
                        processes.append(server)
                    except BaseException:
                        os.close(read_fd)
                        raise
                    finally:
                        os.close(write_fd)
                    import select
                    try:
                        if not select.select([read_fd], [], [], 10)[0]:
                            raise RuntimeError('Xvfb no inició en 10 segundos.')
                        display = os.read(read_fd, 64).decode().strip()
                    finally:
                        os.close(read_fd)
                    if not display:
                        diagnostics.flush()
                        raise RuntimeError('Xvfb no pudo asignar display: ' + (tmp / 'display.log').read_text()[-1800:])
                    env.pop('WAYLAND_DISPLAY', None)
                    env.pop('WAYLAND_SOCKET', None)
                    env.update(DISPLAY=':' + display, WINIT_UNIX_BACKEND='x11', LIBGL_ALWAYS_SOFTWARE='1')
                args = ['alacritty', '--class', token, '--title', 'SisLabForge · Alacritty / fish']
                args += capture_options(profile)
                args += ['-e', fish, '--login', '--interactive', '-C', 'source ' + fish_quote(runner)]
                terminal = subprocess.Popen(args, cwd=cwd, env=env, stdout=diagnostics, stderr=diagnostics, start_new_session=True)
                processes.append(terminal)
                deadline = time.monotonic() + timeout
                window = None
                while time.monotonic() < deadline:
                    if terminal.poll() is not None:
                        raise RuntimeError('Alacritty terminó antes de capturar: ' + (tmp / 'display.log').read_text()[-1500:])
                    ready, proceed = Path(str(status_path) + '.compiled'), Path(str(status_path) + '.continue')
                    if capture_compilation and ready.exists() and not proceed.exists():
                        time.sleep(.4)
                        capture_image(output.with_name(output.stem + '-compilacion.png'), backend, env, token, timeout)
                        proceed.write_text('1')
                        deadline = time.monotonic() + timeout
                    if marker.exists():
                        if backend=='cosmic':
                            window=True
                            break
                        if use_x:
                            found = subprocess.run(['xdotool', 'search', '--onlyvisible', '--class', token], env=env, capture_output=True, text=True, timeout=5)
                            window = found.stdout.strip().splitlines()
                            if window:
                                window = window[-1]
                                break
                        else:
                            found = subprocess.run(['hyprctl', 'clients', '-j'], capture_output=True, text=True, check=True, timeout=5)
                            window = next((c for c in json.loads(found.stdout) if c.get('class') == token), None)
                            if window:
                                break
                    time.sleep(.1)
                else:
                    raise TimeoutError(f'La actividad superó {timeout}s; se cerrará únicamente su terminal.')
                time.sleep(.4)  # Allow the compositor to finish painting after the completion marker.
                capture_image(output, backend, env, token, timeout, window=window)
                rc = int(marker.read_text())
                if steps:
                    records=read_step_results(status_path,normalize_steps(command,steps))
                    if rc==0 and len(records)!=len(steps): raise RuntimeError('Faltan pasos de ejecución; la sesión no está completa.')
                    save(output.with_suffix('.steps.json'),{'exit_code':rc,'steps':records})
                return rc, log
            finally:
                import signal
                for process in reversed(processes):
                    if process.poll() is None:
                        if process is not server:
                            os.killpg(process.pid, signal.SIGTERM)
                        else:
                            process.terminate()
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            if process is not server:
                                os.killpg(process.pid, signal.SIGKILL)
                            else:
                                process.kill()
                            process.wait()


def capture(command, output, cwd, timeout=120, profile=None, steps=None, paginate=True, capture_compilation=False):
    """Capture execution, then paginate long logs in additional real terminal windows."""
    import re
    import textwrap
    output = Path(output).resolve()
    # Remove pages from a previous run of this exact output, never another terminal's files.
    for old in output.parent.glob(output.stem + '-page*.png'):
        old.unlink()
    window_options = {"profile": profile} if profile else {}
    if steps: window_options['steps']=steps
    if capture_compilation: window_options['capture_compilation']=True
    rc, log = _capture_window(command, output, cwd, timeout, **window_options)
    if not paginate:
        return rc, log
    raw = log.read_text(encoding='utf-8', errors='replace')
    plain = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', raw)
    lines = [part for line in plain.splitlines() for part in (textwrap.wrap(line.expandtabs(4), width=98, replace_whitespace=False, drop_whitespace=False) or [''])]
    if paginate and len(lines) > 20:
        pages = [lines[i:i+18] for i in range(0, len(lines), 18)]
        if len(pages) > 50:
            raise ValueError('La salida requiere más de 50 capturas. Divide la actividad o imprime un resumen verificable y conserva los datos completos.')
        with tempfile.TemporaryDirectory(prefix='labforge-pages-') as tmp:
            for i, page in enumerate(pages, 1):
                source = Path(tmp) / f'pagina-{i:02d}.txt'
                source.write_text(f'Salida registrada · página {i}/{len(pages)}\n' + '\n'.join(page) + '\n', encoding='utf-8')
                image = output.with_name(output.stem + f'-page{i:02d}.png')
                page_options={key:value for key,value in window_options.items() if key not in ('steps', 'capture_compilation')}
                _, page_log = _capture_window('cat ' + fish_quote(source), image, cwd, timeout, **page_options)
                page_log.unlink(missing_ok=True)
    return rc, log


def run_task(path, task_id):
    path = Path(path).resolve()
    base, report = path.parent, load(path)
    task = next((t for t in report.get('workflow', {}).get('tasks', []) if t['id'] == task_id), None)
    if not task:
        raise ValueError(f'Actividad desconocida: {task_id}')
    if any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in task_id) or not task_id:
        raise ValueError('ID de actividad inválido.')
    cwd = resolve(base, task.get('cwd', '.')).resolve()
    output = base / 'evidencias/capturas' / f'{task_id}.png'
    print(f'Ejecutando en fish: {task["command"]}', flush=True)
    started = time.time()
    steps=task.get('steps') or []
    if steps: normalize_steps(task['command'],steps)
    observed_steps=[]
    captures = []
    if task.get('capture', True):
        selected_profile = report.get('workflow', {}).get('capture_profile')
        selected_profile = resolve(base, selected_profile) if selected_profile else ROOT / 'assets/terminal/capture.toml'
        capture_args = {'steps': steps} if steps else {}
        if task.get('capture_pages') is False:
            capture_args['paginate'] = False
        if task.get('capture_compilation'):
            capture_args['capture_compilation'] = True
        rc, temp_log = capture(task['command'], output, cwd, task.get('timeout', 120), profile=selected_profile, **capture_args)
        if steps:
            observed_steps=load(output.with_suffix('.steps.json'))['steps']
        if task.get('capture_compilation'):
            captures.append(str(output.with_name(output.stem + '-compilacion.png').relative_to(base)))
        captures.append(str(output.relative_to(base)))
        captures.extend(str(p.relative_to(base)) for p in sorted(output.parent.glob(output.stem + '-page*.png')))
    else:
        temp_log = base / 'evidencias/logs' / f'{task_id}.txt'
        temp_log.parent.mkdir(parents=True, exist_ok=True)
        if steps:
            with tempfile.TemporaryDirectory(prefix='labforge-direct-') as tmp:
                tmp=Path(tmp); marker=tmp/'exit'; status=tmp/'steps.status'; runner=tmp/'session.fish'
                runner.write_text(capture_runner(task['command'],cwd,temp_log,marker,steps=steps,status_path=status))
                with (tmp/'console.txt').open('w') as console:
                    process=subprocess.Popen(['fish','--login','--interactive','-c','source '+fish_quote(runner)],
                                             cwd=cwd,stdout=console,stderr=subprocess.STDOUT,start_new_session=True)
                    try:
                        process.wait(timeout=task.get('timeout',120))
                        rc=int(marker.read_text()) if marker.exists() else (process.returncode or 1)
                    except subprocess.TimeoutExpired:
                        import signal
                        os.killpg(process.pid,signal.SIGKILL);process.wait();rc=124
                    finally:
                        if process.poll() is None:
                            import signal
                            os.killpg(process.pid,signal.SIGKILL);process.wait()
                observed_steps=read_step_results(status,normalize_steps(task['command'],steps))
                if rc==0 and len(observed_steps)!=len(steps):rc=1
        else:
            with temp_log.open('w') as f:
                process = subprocess.Popen(['fish', '--login', '-c', task['command']], cwd=cwd,
                                           stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
                try:
                    rc = process.wait(timeout=task.get('timeout', 120))
                except subprocess.TimeoutExpired:
                    import signal
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                    rc = 124
                finally:
                    if process.poll() is None:
                        import signal
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait()
    log = base / 'evidencias/logs' / f'{task_id}.txt'
    log.parent.mkdir(parents=True, exist_ok=True)
    if temp_log != log:
        shutil.move(temp_log, log)
    artifacts = [str(log.relative_to(base)), *captures, *task.get('sources', []), *task.get('outputs', [])]
    if captures:
        artifacts.append(str(selected_profile.resolve()))
        if steps: artifacts.append(str(output.with_suffix('.steps.json').relative_to(base)))
    missing = [a for a in artifacts if not resolve(base, a).is_file()]
    manifest = {'id': task_id, 'command': task['command'], 'cwd': str(cwd), 'shell': 'fish',
                'terminal': 'alacritty' if captures else None,
                'capture_backend': ('cosmic' if 'COSMIC' in os.environ.get('XDG_CURRENT_DESKTOP','').upper() else 'hyprland' if os.environ.get('HYPRLAND_INSTANCE_SIGNATURE') else 'xvfb') if captures else None,
                'capture_profile': str(selected_profile.resolve()) if captures else None,
                'capture_pages': task.get('capture_pages', True),
                'capture_compilation': task.get('capture_compilation', False),
                'prompt': 'user-fish-config' if captures else None, 'exit_code': rc,
                'started_at': started, 'duration_seconds': round(time.time() - started, 3),
                'captures': captures, 'steps': steps, 'observed_steps': observed_steps, 'log': str(log.relative_to(base)), 'missing': missing,
                'hashes': {a: digest(resolve(base, a)) for a in artifacts if resolve(base, a).is_file()}}
    save(base / 'evidencias' / f'{task_id}.json', manifest)
    if missing:
        raise RuntimeError('La actividad no produjo: ' + ', '.join(missing))
    if rc:
        raise RuntimeError(f'Actividad {task_id} terminó con código {rc}. Ver {log}')
    print(f'Evidencia registrada: {task_id} ({manifest["duration_seconds"]}s)', flush=True)


def render(path, out=None, fmt='both', template=None, draft=False):
    from student_report import build, build_generic
    path = Path(path).resolve()
    report, base = load(path), path.parent
    errors, warnings = validate(report, base, final=not draft)
    for warning in warnings:
        print('Aviso: ' + warning, flush=True)
    if errors:
        raise ValueError('\n'.join(errors))
    workflow = report.get('workflow', {})
    template = template or workflow.get('template')
    template = resolve(base, template) if template else None
    out = resolve(base, out or report.get('workflow', {}).get('output_dir') or 'entrega').resolve()
    out.mkdir(parents=True, exist_ok=True)
    target = out / (path.stem + '.docx')
    if workflow.get('report_profile') == 'generic':
        build_generic(report, template, target, base)
    else:
        build(report, template or ROOT / 'assets/templates/estudiante.docx', target, base)
    print(f'DOCX: {target}', flush=True)
    if fmt in ('pdf', 'both'):
        with tempfile.TemporaryDirectory(prefix='labforge-lo-') as tmp:
            env = os.environ.copy()
            env.update(SAL_USE_VCLPLUGIN='svp', XDG_CACHE_HOME=str(Path(tmp) / 'cache'))
            proc = subprocess.run(['libreoffice', '-env:UserInstallation=' + (Path(tmp) / 'profile').as_uri(),
                                   '--headless', '--norestore', '--convert-to', 'pdf', '--outdir', tmp, str(target)],
                                  capture_output=True, text=True, timeout=300, env=env)
            pdf = Path(tmp) / target.with_suffix('.pdf').name
            if proc.returncode or not pdf.is_file():
                raise RuntimeError(f'LibreOffice terminó con código {proc.returncode} sin producir PDF. El DOCX se conserva en {target}. Revisa la disponibilidad de LibreOffice y la sesión/permisos del sistema. ' + proc.stdout + proc.stderr)
            shutil.move(pdf, out / pdf.name)
            print(f'PDF: {out / pdf.name}', flush=True)
    return target


def asset_inventory(input_path=None):
    """Return actual available assets and honest capability boundaries for any caller."""
    import zipfile
    assets = []
    for path in sorted((ROOT / 'assets/templates').glob('*.docx')):
        with zipfile.ZipFile(path) as archive:
            embedded = [name for name in archive.namelist() if name.startswith('word/media/')]
        assets.append({'id': path.stem, 'kind': 'student_template', 'path': str(path),
                       'embedded_media': len(embedded), 'sha256': digest(path)})
    for path in sorted((ROOT / 'assets/terminal').glob('*.toml')):
        assets.append({'id': path.stem, 'kind': 'capture_profile', 'path': str(path),
                       'alacritty_options': capture_options(path), 'sha256': digest(path)})
    for path in sorted((ROOT / 'assets/previews').glob('*.svg')):
        assets.append({'id': path.stem, 'kind': 'tui_design_preview', 'path': str(path),
                       'report_evidence': False})
    result = {'root': str(ROOT), 'assets': assets,
              'report_profiles': {
                  'generic': {'locales': list(REPORT_LOCALES), 'custom_sections': True,
                              'template': 'Optional DOCX starter; report sections are appended'},
                  'lab07-estudiante': {'locales': ['es'], 'custom_sections': False,
                                       'template': 'Four-table student DOCX'},
              },
              'defaults': {'report_style': 'lab07-estudiante', 'template': 'estudiante', 'capture_profile': 'capture',
                           'capture_terminal': 'alacritty', 'shell': 'fish', 'prompt': 'user-fish-config', 'outputs': ['docx','pdf'], 'output_dir': 'entrega'},
              'capabilities': {'style': 'Four-table student profile',
                               'custom_template': 'Compatible four-table DOCX through workflow.template',
                               'custom_capture': 'Per-laboratory TOML through workflow.capture_profile; preserves real prompt',
                               'custom_logo': 'Prepare a compatible template copy; not an automatic image-switch option',
                               'code_styles': {'mn-gray': 'Editable gray code without frame; default for Métodos Numéricos', 'clean-image': 'Clean local syntax-highlighted images with Pygments; default for other courses'},
                               'custom_typography': 'Requires renderer work and a layout test; not a supported per-report setting',
                               'other_formats': 'Legacy exporters; student visual equivalence is not verified',
                               'tui_previews': 'Design only; never report screenshots'}}
    if input_path:
        path = Path(input_path).resolve(); report = load(path)
        result['selected'] = report.get('workflow', {})
        result['lab_directory'] = str(path.parent)
    return result


def desktop_access():
    """Probe inherited session sockets; file visibility alone does not grant IPC access."""
    import socket
    from urllib.parse import unquote
    runtime=os.environ.get('XDG_RUNTIME_DIR','')
    wayland=os.environ.get('WAYLAND_DISPLAY','')
    candidates=[]
    if wayland:
        candidates.append(('Wayland',str(Path(runtime)/wayland) if not Path(wayland).is_absolute() else wayland))
    bus=os.environ.get('DBUS_SESSION_BUS_ADDRESS','')
    for address in bus.split(';'):
        if address.startswith('unix:'):
            fields=dict(item.split('=',1) for item in address[5:].split(',') if '=' in item)
            if 'path' in fields: candidates.append(('D-Bus',unquote(fields['path'])));break
    records=[]
    for name,path in candidates:
        record={'service':name,'path':path,'exists':Path(path).exists(),'connected':False}
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as connection:
                connection.settimeout(1)
                connection.connect(path)
            record['connected']=True
        except OSError as error:
            record.update(errno=error.errno,error=str(error))
        records.append(record)
    return records


def doctor():
    import importlib.util
    problems = []
    print('SisLabForge · diagnóstico del entorno')
    for module in ('docx', 'PIL', 'matplotlib', 'pygments'):
        available = importlib.util.find_spec(module) is not None
        print(f'{"OK" if available else "FALTA"} Python: {module}')
        if not available: problems.append(module)
    for executable in ('fish', 'alacritty', 'pdftotext', 'libreoffice'):
        found = shutil.which(executable)
        print(f'{"OK" if found else "FALTA"} {executable}: {found or "no disponible"}')
        if not found: problems.append(executable)
    optional_json5 = importlib.util.find_spec('json5') is not None
    print('JSON5 extendido: ' + ('disponible' if optional_json5 else 'opcional no instalado; JSON estándar funciona'))
    desktop=os.environ.get('XDG_CURRENT_DESKTOP','no informado')
    print('Escritorio detectado: ' + desktop)
    try:
        backend=capture_backend()
        names={'cosmic':'COSMIC · Alacritty nativo + cosmic-screenshot (portal)',
               'hyprland':'Hyprland · Alacritty + grim', 'xvfb':'Alacritty real en Xvfb'}
        print('Backend de captura: ' + names[backend])
    except RuntimeError as error:
        print('Backend de captura: ' + str(error))
        problems.append('backend gráfico')
    for record in desktop_access():
        print(('OK' if record['connected'] else 'BLOQUEADO')+' '+record['service']+': '+record['path']+' '+record.get('error','conexión local disponible'))
        if not record['connected']: problems.append(record['service']+' inaccesible')
    print('Plantilla estudiante: ' + str(ROOT / 'assets/templates/estudiante.docx'))
    print('La presencia de las herramientas no comprueba permisos gráficos. Ejecuta una captura y una exportación de prueba para verificarlos.')
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('doctor')
    p = commands.add_parser('inventory'); p.add_argument('--input'); p.add_argument('--out')
    p = commands.add_parser('init')
    p.add_argument('directory'); p.add_argument('--guide'); p.add_argument('--language', default='generic'); p.add_argument('--title')
    p.add_argument('--profile', choices=REPORT_PROFILES, default='lab07-estudiante')
    p.add_argument('--locale', choices=REPORT_LOCALES, default='es')
    p = commands.add_parser('extract'); p.add_argument('file'); p.add_argument('--out')
    p = commands.add_parser('validate'); p.add_argument('input'); p.add_argument('--final', action='store_true')
    p = commands.add_parser('run'); p.add_argument('input'); p.add_argument('--task', required=True)
    from capture_session import add_arguments
    add_arguments(commands.add_parser('capture-session', help='capturas por lotes desde el escritorio del usuario'))
    p = commands.add_parser('render'); p.add_argument('input'); p.add_argument('--out'); p.add_argument('--format', choices=['docx', 'pdf', 'both'], default='both'); p.add_argument('--template'); p.add_argument('--draft', action='store_true')
    p = commands.add_parser('capture'); p.add_argument('--command', required=True); p.add_argument('--out', required=True); p.add_argument('--cwd', default='.'); p.add_argument('--timeout', type=int, default=120)
    args = parser.parse_args()
    if args.action == 'inventory':
        value = asset_inventory(args.input)
        if args.out: save(args.out, value)
        else: print(json.dumps(value, ensure_ascii=False, indent=2))
    elif args.action == 'doctor':
        return doctor()
    elif args.action == 'init':
        init_lab(args.directory, args.guide, args.language, args.title, profile=args.profile, locale=args.locale)
    elif args.action == 'extract':
        content = extract(args.file)
        if args.out:
            Path(args.out).write_text(content, encoding='utf-8')
        else:
            print(content)
    elif args.action == 'validate':
        path = Path(args.input).resolve()
        errors, warnings = validate(load(path), path.parent, args.final)
        for warning in warnings: print('Aviso: ' + warning)
        for error in errors: print('Error: ' + error)
        if errors: return 1
        print('Validación completada.')
    elif args.action == 'run':
        run_task(args.input, args.task)
    elif args.action == 'capture-session':
        from capture_session import dispatch
        return dispatch(args)
    elif args.action == 'render':
        render(args.input, args.out, args.format, args.template, args.draft)
    elif args.action == 'capture':
        rc, log = capture(args.command, args.out, Path(args.cwd).resolve(), args.timeout)
        print(f'Captura: {args.out}\nLog: {log}\nCódigo de salida: {rc}')
        return rc
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print(f'Error: {error}', file=sys.stderr)
        sys.exit(1)
