# Capturas y evidencias

La CLI y la TUI delegan las capturas de terminal en el motor Python compartido. Las entradas públicas son `scripts/labforge.py capture` para una orden y `scripts/capture_session.py` para un lote de actividades. Su implementación está en `scripts/sislabforge_runtime/`.

```sh
python3 scripts/labforge.py capture --command 'python3 src/ejercicio.py' --cwd /ruta/laboratorio --out /ruta/laboratorio/evidencias/ejercicio.png
python3 scripts/capture_session.py /ruta/laboratorio/lab.json5 --plan
```

El motor ejecuta en Alacritty con fish y el prompt del usuario. Detecta COSMIC y usa el portal `cosmic-screenshot`, que requiere seleccionar y guardar la ventana. En Hyprland usa `hyprctl` y `grim`; el backend Xvfb usa una ventana Alacritty real aislada. Consulta [acceso a COSMIC](../skills/informes-laboratorio-generico/references/acceso-cosmic.md) para restricciones del escritorio.

Cada ejecución guarda log y manifiesto con hashes. Las tareas con pasos pueden guardar compilación y resultado por separado; los programas que no terminan se interrumpen mediante Ctrl+C en una PTY. La paginación puede mostrar el log registrado en ventanas adicionales. El motor administra únicamente los procesos de su operación.

El recorte conserva los píxeles del contenido, elimina el espacio vacío exterior y deja margen. En el informe las capturas usan una escala común para conservar igual tamaño de letra, y las imágenes reciben un borde gris simple. La fórmula y los parámetros están en [el perfil visual](../skills/informes-laboratorio-generico/references/estilo-estudiante.md#capturas-recortadas-escala-uniforme-y-bordes).

Las ilustraciones de código y las vistas de diseño en `assets/previews/` no acreditan ejecución. Registra tu propia ejecución para incorporar evidencia al informe.
