# TUI

La interfaz usa Ratatui y el mismo motor de la CLI. Tiene inicio con laboratorios locales, panel de workspace, paleta de acciones buscable y cinco vistas: resumen, informe, actividades, evidencias y guía. Los trabajos emiten logs en segundo plano y la navegación permanece disponible.

`Ctrl+P` abre las acciones. `Tab` cambia de vista y `Ctrl+1…5` salta directamente. `↑/↓` selecciona elementos, `PgUp/PgDn` desplaza el detalle, `Ctrl+S` guarda y `Ctrl+B` oculta el panel lateral. `Esc` vuelve al resumen. `Ctrl+C` protege los cambios pendientes y las operaciones activas.

Crea con `/new ruta`, abre con `/open archivo.json5`, importa con `/guide documento.pdf` y completa datos con `/set campo valor`. Los campos incluyen titulo, curso, numero, periodo, ciclo, fecha, hora, docente, integrantes (separados por punto y coma), cui, grupo y lenguaje.

`/task id comando fish` registra una actividad; `/run` ejecuta la seleccionada o `/run id` una concreta. `/edit` abre el archivo de contenido con `$EDITOR`; `/text seccion texto` añade un párrafo. `/validate` revisa requisitos; `/draft` y `/export` producen borradores o entregas DOCX/PDF. `/files` abre el directorio.

La TUI administra el flujo. La skill de SisLabForge guía al agente para resolver la guía y preparar la redacción; no hay un modelo de IA implícito en el cuadro de comandos.
