#!/usr/bin/env python3
"""Preview or explicitly install the laboratory's clean Starship profile, with backup."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / 'assets/starship/tokyo-clean.toml'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config-root', type=Path, default=Path.home()/'.config')
    parser.add_argument('--apply', action='store_true', help='instalar con respaldo del archivo anterior')
    args = parser.parse_args()
    text = PROFILE.read_text()
    data = tomllib.loads(text)
    if data.get('cmd_duration', {}).get('disabled') is not True or '$cmd_duration' in data['format']:
        raise ValueError('El perfil debe omitir la duración de comandos.')
    env = dict(os.environ, STARSHIP_CONFIG=str(PROFILE))
    preview = subprocess.run(['starship', 'prompt', '--status', '0', '--cmd-duration', '12505',
                              '--terminal-width', '110', '--path', str(Path.cwd())],
                             env=env, check=True, capture_output=True, text=True)
    if preview.stderr.strip():
        raise RuntimeError('Starship informó un problema: '+preview.stderr)
    print('Vista previa del prompt producido por Starship (no es una captura):')
    print(preview.stdout)
    if not args.apply:
        print('Perfil:', PROFILE)
        print('Para instalar desde tu terminal: python3 '+str(ROOT / 'scripts/configure_starship.py')+' --apply')
        return
    root = args.config_root.expanduser()
    target = root/'starship.toml'
    if target.exists() and target.read_text() == text:
        print('El perfil ya está instalado.')
        return
    root.mkdir(parents=True, exist_ok=True)
    if target.exists():
        backup = root/'starship-respaldos'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ.toml')
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, backup)
        print('Respaldo:', backup)
    temporary = target.with_name('starship.toml.instalando')
    try:
        temporary.write_text(text)
        if target.exists():shutil.copystat(target, temporary)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    print('Instalado:', target)
    print('La configuración actual de fish ya carga ese archivo. Pulsa Enter o abre otra terminal.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit('No se pudo configurar Starship: '+str(error))
