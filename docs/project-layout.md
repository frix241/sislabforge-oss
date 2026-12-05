# Organización y mantenimiento

SisLabForge es el proyecto fuente. `../LabForge` es su distribución portable: se actualiza con `python3 scripts/package_labkit.py ../LabForge`, conservando las guías y proyectos del usuario. Los laboratorios se guardan en carpetas de curso, fuera de las herramientas.

| Ruta | Responsabilidad |
|---|---|
| `crates/` | Modelo, CLI/TUI, capturadores y generadores Rust |
| `scripts/*.py` | Entradas públicas usadas por personas, laboratorios y Rust |
| `scripts/sislabforge_runtime/` | Implementación Python compartida |
| `assets/` | Plantillas, perfil de terminal, tema y vistas de diseño |
| `skills/` | Procedimiento y referencias del asistente |
| `tests/` | Pruebas automáticas del motor y de la distribución |
| `examples/` | Ejemplos mínimos reproducibles |
| `docs/` | Documentación fuente |
| `plugins/` | Plugins de ejemplo |
| `target/`, `build/` | Compilación Rust y documentación generada |

## Código Python

Los lanzadores públicos conservan las rutas anteriores. Al importarlos, exponen el mismo módulo de implementación, de modo que las pruebas y consumidores siguen compartiendo sus funciones y estado. Modifica el código en `scripts/sislabforge_runtime/` y distribúyelo mediante el empaquetador.

| Módulo | Responsabilidad |
|---|---|
| `labforge.py` | CLI, tareas, evidencias, validación y exportación |
| `capture_session.py` | Lotes de capturas, recuperación y finalización |
| `terminal_step.py` | Ejecución en PTY y envío de Ctrl+C |
| `student_report.py` | Contenido y acabado de imágenes del DOCX |
| `render_code.py` | Ilustraciones de código desde fuentes |
| `workspace_wizard.py` | Preparación de prácticas por curso y prompt para el asistente |
| `configure_starship.py` | Preparación y aplicación explícita del tema de prompt |

`package_labkit.py`, `install.sh` y `generate_docx_template.py` son herramientas de distribución, instalación y compatibilidad. `capture_real_terminal.sh` conserva el acceso de captura desde shell. Las dependencias Python están en `scripts/requirements.txt`.

## Comandos de mantenimiento

Desde la raíz del proyecto:

```sh
python3 scripts/labforge.py --help
python3 scripts/labforge.py inventory
python3 -m unittest discover -s tests -v
cargo test --workspace --offline
python3 scripts/package_labkit.py ../LabForge
```

`just test` reúne las pruebas de Rust y Python; `just package` actualiza el kit portable. El perfil de imágenes se documenta en [la referencia visual de la skill](../skills/informes-laboratorio-generico/references/estilo-estudiante.md#capturas-recortadas-escala-uniforme-y-bordes).
