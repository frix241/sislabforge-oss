#!/usr/bin/env python3
"""Package the provider-independent laboratory workspace, keeping user documents intact."""
import argparse
from pathlib import Path
import shutil
from labforge import ROOT


def package(destination):
    dest=Path(destination).resolve()
    dest.mkdir(parents=True,exist_ok=True)
    for name in ('scripts','assets','skills','examples','bin','entradas','laboratorios'):(dest/name).mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'LICENSE', dest / 'LICENSE')
    if not (dest/'workspace.json').exists():
        (dest/'workspace.json').write_text('{\n  \"labs_root\": \"..\"\n}\n')
    for name in ('labforge.py','student_report.py','render_code.py','workspace_wizard.py','capture_session.py','terminal_step.py','configure_starship.py','requirements.txt','capture_real_terminal.sh'):
        shutil.copy2(ROOT/'scripts'/name,dest/'scripts'/name)
    for name in ('labforge_mcp.py', 'requirements-mcp.txt'):
        shutil.copy2(ROOT / 'scripts' / name, dest / 'scripts' / name)
    (dest / 'docs').mkdir(exist_ok=True)
    for name in ('mcp.md', 'mcp.en.md'):
        shutil.copy2(ROOT / 'docs' / name, dest / 'docs' / name)
    shutil.copytree(ROOT/'scripts/sislabforge_runtime', dest/'scripts/sislabforge_runtime',
                    dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
    for name in ('assets','skills','examples'):
        shutil.copytree(ROOT/name,dest/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','target','out','evidencias'))
    shutil.copy2(ROOT/'assets/lab_template.json5',dest/'assets/lab_template.json5')
    (dest/'iniciar.py').write_text('''#!/usr/bin/env python3
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
from workspace_wizard import main
try:
    main(ROOT)
except (ValueError,OSError) as error:
    print('No se pudo preparar:',error)
    raise SystemExit(1)
''')
    (dest/'INICIAR.fish').write_text('''#!/usr/bin/env fish
set -l kit (path resolve (status dirname))
python3 "$kit/iniciar.py"
''')
    binary=ROOT/'target/release/sislabforge'
    if binary.exists():
        shutil.copy2(binary,dest/'bin/sislabforge.bin')
        wrapper=dest/'bin/sislabforge'
        wrapper.write_text('''#!/usr/bin/env sh
KIT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export SISLABFORGE_HOME="$KIT_ROOT"
exec "$KIT_ROOT/bin/sislabforge.bin" "$@"
''');wrapper.chmod(0o755)
    (dest/'LEEME.md').write_text('''# SisLabForge — kit portable

1. Copia aquí la **guía del laboratorio**, en PDF o DOCX. Puedes usar también `entradas/` o una subcarpeta por práctica dentro de `entradas/`.
2. Si tienes un **formato estudiante propio**, copia también ese DOCX. El formato abierto de SisLabForge ya viene incluido.
3. Ejecuta `python3 iniciar.py` o `fish INICIAR.fish` desde esta carpeta.
4. El iniciador preguntará **qué laboratorio harás**, qué guía usar, curso y su carpeta, lenguaje, formato, estilo de código, extensión y perfil de captura.
5. Abre `<carpeta del curso>/<LabNN>/PROMPT_PARA_LLM.md` con DeepSeek u otro asistente con acceso a estos archivos y terminal. Ese asistente sigue la skill incluida para resolver, ejecutar, comprobar y redactar.

El iniciador no contiene un modelo de IA ni afirma resolver la guía por sí solo. Prepara un proyecto reproducible para tu asistente. Sin herramientas de archivos/terminal, proporciona al modelo los archivos y ejecuta sus comandos localmente; no atribuyas al modelo resultados que no se hayan ejecutado.

**Métodos Numéricos:** código editable en fondo gris, sin marco ni imagen. **Otros cursos:** imágenes de código limpias y coloreadas, generadas localmente con Pygments; son ilustraciones de fuente, no capturas de ejecución.

Las capturas de ejecución usan tu Alacritty con fish y Starship reales. El acabado aplica recorte del espacio vacío, escala uniforme de letra y bordes grises simples; consulta `skills/informes-laboratorio-generico/references/estilo-estudiante.md`. El perfil local mejora contraste y legibilidad, sin inventar usuario ni cambiar tu configuración global. Las sesiones de varios pasos muestran las órdenes reales de compilación y ejecución, sin el coordinador Python. Para capturar por lotes desde tu terminal gráfica usa `python3 scripts/labforge.py capture-session /ruta/curso/LabNN/lab.json5`. Repite la orden para reanudar. Consulta `skills/informes-laboratorio-generico/references/acceso-cosmic.md` si el agente no puede conectarse al escritorio. DOCX/PDF mantienen el estilo estudiante de Lab07; la guía actual define el contenido.

## Herramientas y archivos

- `scripts/`: lanzadores públicos y dependencias.
- `scripts/sislabforge_runtime/`: implementación compartida; este es el código que se mantiene.
- `assets/`: plantilla estudiante, perfil de captura y vistas de diseño (estas últimas no son evidencia).
- `skills/informes-laboratorio-generico/`: procedimiento y guías para el asistente.
- `examples/`: dos ejemplos mínimos de sintaxis, no entregas académicas.
- `workspace.json`: ubicación de las carpetas de cursos; por defecto es la carpeta superior.
- `<curso>/LabNN/`: cada práctica conserva `src/`, `evidencias/` y `entrega/` junto a su guía y configuración. No se mezclan sus resultados con las herramientas.
- `bin/sislabforge`: TUI/CLI opcional, si el binario se incluyó para este sistema.

Se requiere Python 3.11+ y las dependencias de `scripts/requirements.txt`. Para capturas: Alacritty, fish y un backend gráfico accesible (COSMIC/cosmic-screenshot con selección de ventana, Hyprland/grim o Xvfb/xdotool/ImageMagick). Para PDF: LibreOffice. El compilador/intérprete del laboratorio debe estar instalado.

```sh
python3 -m pip install -r scripts/requirements.txt
python3 scripts/labforge.py doctor
python3 scripts/labforge.py inventory
```

Para conectar Codex o Claude Desktop sin usar la TUI, consulta [MCP en español](docs/mcp.md) o [MCP in English](docs/mcp.en.md). Usa dependencias propias y una raíz de trabajo explícita.

SisLabForge se distribuye bajo la [licencia MIT](LICENSE).

Los documentos que coloques y los proyectos existentes se conservan al actualizar el kit. Las actualizaciones reemplazan únicamente sus herramientas y assets distribuidos.
''',encoding='utf-8')
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination');a=p.parse_args()
    print('Kit preparado:',package(a.destination))
