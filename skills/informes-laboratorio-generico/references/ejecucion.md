# Ejecución, evidencias y recuperación

Usa Python 3.11 o posterior y las dependencias de `scripts/requirements.txt`. El motor expone sus argumentos con `--help` y los de cada comando con `COMANDO --help`. No requiere un SDK de IA.

## Secuencia mínima

```sh
python3 "/ruta/sislabforge/scripts/labforge.py" doctor
python3 "/ruta/sislabforge/scripts/labforge.py" inventory
python3 "/ruta/sislabforge/scripts/labforge.py" init "/ruta/lab" --guide "/ruta/guia.pdf" --language python --title "Título"
python3 "/ruta/sislabforge/scripts/labforge.py" run "/ruta/lab/lab.json5" --task e01
python3 "/ruta/sislabforge/scripts/labforge.py" validate "/ruta/lab/lab.json5" --final
python3 "/ruta/sislabforge/scripts/labforge.py" render "/ruta/lab/lab.json5" --out "/ruta/lab/out" --format both
```

Entre `init` y `run`, el asistente debe escribir las soluciones, los bloques, las tareas y la cobertura de la guía. El motor no resuelve enunciados ni redacta por sí solo. Usa `examples/python/lab.json5` o `examples/octave/lab.json5` en la raíz del proyecto como ejemplo de sintaxis; son demostraciones incompletas.

## Qué revisar en cada tarea

- Comando y sintaxis fish correctos; fuentes y salidas declaradas desde el directorio del JSON.
- Código de salida del proceso y archivo `evidencias/ID.json` producido por el motor.
- Valores, unidades, dimensiones y errores en `evidencias/logs/ID.txt`.
- Capturas actuales y legibles; si existen `ID-pageNN.png`, incluir las necesarias y actualizar las referencias de figuras.
- Hashes actuales de código, datos, resultados y perfil. Los manifiestos se generan al ejecutar, no se escriben para simular un resultado.

## Fallos que requieren una decisión explícita

| Fallo observado | Acción útil | Estado de la entrega |
|---|---|---|
| Alacritty/Xvfb/Wayland no inicia | Conservar error; verificar cálculos con `capture: false` en una copia de trabajo | Capturas pendientes; no entrega final |
| Octave no ofrece toolkit gráfico | Consultar `available_graphics_toolkits`; separar cálculos de gráficas; adaptar copias documentadas | No declarar que Octave produjo figuras que no pudo crear |
| Una librería o compilador falta | Identificar dependencia; instalar solo con autorización/permisos existentes o informar lo pendiente | No reemplazar silenciosamente el lenguaje requerido |
| LibreOffice no exporta | Conservar DOCX, registrar error y dejar PDF pendiente | No sustituir por un PDF de otro diseño ni afirmar revisión de páginas |
| Cálculo falla | Corregir causa, repetir tarea y revisar datos | Nunca usar resultados de una ejecución fallida |
| Fuentes o perfil cambiaron | Repetir las tareas afectadas | Evidencia anterior obsoleta |

Cuando una herramienta gráfica no existe, generar gráficas con otro programa a partir de datos exportados puede ser válido si la guía lo permite; documenta exactamente quién calculó los datos y quién dibujó la gráfica. Eso no autoriza reconstruir terminales o prompts como imágenes.

Un borrador puede sustituir una figura imposible por un aviso textual visible que indique la evidencia pendiente. Usa otro archivo de entrada para ese borrador y conserva el informe final con sus requisitos reales. No borres errores ni marques cobertura como terminada para forzar la exportación.

## Ubicación de la entrega

La estructura queda en `RAIZ_LABS/CURSO/LabNN/`: fuentes en `src/`, evidencias en `evidencias/` y resultados en `entrega/`. `workspace.json` del kit define `labs_root`; `workflow.output_dir` puede elegir una subcarpeta de la práctica. Si se omite `--out`, `render` usa esa configuración o `entrega`. Un `--out` relativo también se resuelve desde la práctica; una ruta absoluta explícita elige su destino literal. No dejes la entrega por accidente en la carpeta de herramientas ni en el cwd de quien ejecutó el comando.

## Órdenes visibles y pasos

Usa `steps` para una sesión que compile y ejecute; cada `command` se muestra con el prompt real de fish y después se evalúa literalmente. El campo `command` de la tarea resume esas mismas órdenes; `steps` define la ejecución cuando existe.

```json
{
  "id": "e01",
  "command": "gcc -Wall -Wextra src/programa.c -o bin/programa; and ./bin/programa",
  "steps": [
    {"command": "gcc -Wall -Wextra src/programa.c -o bin/programa", "expected_exit_codes": [0]},
    {"command": "./bin/programa", "expected_exit_codes": [0]}
  ],
  "cwd": ".", "capture": true, "timeout": 120,
  "sources": ["src/programa.c"], "outputs": ["bin/programa"]
}
```

Prepara `bin/` antes de ejecutar. Si falla la compilación, se detiene la sesión y no se ejecuta un binario anterior. El manifiesto conserva duración y código observado de cada paso; los esperados no reemplazan los reales. Para un ejemplo infinito, conserva el comando nativo y declara `interrupt_after` en ese paso, con salida esperada 130 para un programa que termina por SIGINT. El coordinador envía Ctrl+C mediante una PTY y conserva la interrupción observada en el manifiesto. Usa un criterio aparte para comprobar la salida.

Cuando el informe deba mostrar únicamente las órdenes de la guía, usa `capture_compilation: true` para guardar la compilación antes de ejecutar y `capture_pages: false` para capturar el resultado sin comandos auxiliares. El motor conserva el log completo y sus hashes. Las órdenes del programa se presentan en el informe como bloques `tipo: "comandos"` con el formato de MN/Lab07. Evita volcar logs justificados como párrafos del informe: incluye la captura legible y analiza los resultados en prosa y tablas.

En COSMIC, [la guía de acceso](acceso-cosmic.md) distingue dependencias presentes de sockets accesibles. Un `EPERM` al conectar no se arregla exportando otra vez las variables del escritorio.

Ejemplo de paso infinito: `{"command":"./ejercicio02","interrupt_after":0.4,"expected_exit_codes":[130]}`. El tiempo controla la sesión y no se incorpora al comando mostrado. El programa corre en una PTY; `^C` procede de la disciplina de línea de esa terminal, no de una imagen ni de texto superpuesto.
