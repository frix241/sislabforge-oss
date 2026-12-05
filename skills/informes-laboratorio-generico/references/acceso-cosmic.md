# Capturas desde el escritorio del usuario

## Elegir dónde ejecutar

El diagnóstico debe probar la conexión, no solo la existencia de sockets. Ejecuta `python3 scripts/labforge.py doctor` desde el kit. En COSMIC se necesitan Wayland y D-Bus. Si el agente obtiene `EPERM`, pide comparar esa prueba desde la terminal gráfica del usuario. Los procesos que lance el agente heredan su aislamiento; cambiar de aplicación o envolver la orden en otro script no modifica ese límite.

Cuando el usuario sí conecta, prepara el lote y entrega una orden finita para que lo inicie él. No implementes un servidor que reciba órdenes arbitrarias del agente ni intentes ejecutar fuera de la política mediante intermediarios. La utilidad trabaja solo con las actividades declaradas en el archivo que el usuario selecciona.

## Preparar y ejecutar el lote

Desde la raíz del kit:

```sh
python3 scripts/labforge.py capture-session /ruta/curso/LabNN/lab.json5 --plan
python3 scripts/labforge.py capture-session /ruta/curso/LabNN/lab.json5 --check
python3 scripts/labforge.py capture-session /ruta/curso/LabNN/lab.json5 --task e08
```

`--plan` muestra tareas y la orden de actualización sin ejecutarlas. `--check` comprueba el acceso del proceso actual sin ejecutar ejercicios. En la orden de captura, omitir `--task` selecciona todas las actividades; se puede repetir `--task` para elegir varias. El usuario inicia esta última orden desde su Alacritty normal.

El coordinador comprueba el acceso antes de cambiar evidencia. Abre Alacritty con fish y la configuración real de prompt, ejecuta los `steps` nativos de la práctica y utiliza el backend de captura existente. En COSMIC, el usuario selecciona la ventana «SisLabForge · Alacritty / fish» y guarda como archivo cuando aparece el portal. Con `capture_compilation: true`, el coordinador pausa después de compilar y pide guardar esa ventana; luego continúa con el programa y pide guardar el resultado. `capture_pages: false` evita abrir páginas mediante `cat`. El flujo conserva toda la salida en el log y no promete capturas desatendidas del portal.

Repetir la orden conserva solo las evidencias cuyo manifiesto, comandos, pasos observados, perfil y hashes siguen vigentes y cuyos PNG se abren correctamente. `--retry` fuerza la repetición y archiva la evidencia previa de esas tareas en `evidencias/historico/sesiones/`. Un error detiene el lote; el estado queda en `evidencias/sesiones/ID.json` y las tareas ya completadas se conservan.

## Actualizar el informe al terminar

Si la práctica necesita un generador que inserte las capturas y sus métricas, declara su orden como lista argv en `workflow.capture_finalize`. Por ejemplo, en SO/Lab08:

```json
"capture_finalize": ["python3", "herramientas/generar_sislabforge.py", "--docx-only"]
```

La orden se muestra en el plan y se ejecuta desde la carpeta de la práctica al finalizar las capturas seleccionadas. Su salida se registra en `evidencias/logs/finalizar-ID.txt`. `--no-finalize` permite obtener solo las capturas. Si falla el generador, el lote queda fallido y conserva los PNG y manifiestos válidos; repetir la orden los reutiliza y reintenta la actualización. Elegir DOCX aquí no acredita PDF: exportación y revisión visual siguen siendo tareas propias.

El generador debe validar y vincular la evidencia real al informe. Completar el lote no marca automáticamente cobertura académica, entorno admitido, cuestionario ni revisión visual como realizados. Antes de entregar, revisa los PNG, el documento y la procedencia del entorno que pide la guía.

## Límite comprobado del cliente Linux

En la sesión de agente del 9 de noviembre de 2026, Codex 0.167.0 recibió `network: restricted`; crear un socket Unix funcionó, pero `connect()` a Wayland y D-Bus devolvió `EPERM`. La misma prueba pegada por el usuario desde su terminal normal conectó con ambos servicios. El código del tag correspondiente deniega `SYS_connect` en ese modo. [Implementación](https://github.com/openai/codex/blob/rust-v0.167.0/codex-rs/linux-sandbox/src/seccomp.rs#L185-L213).

El proxy `x-unix-socket` de esa versión se documenta como exclusivo de macOS. Por eso la propuesta anterior de añadir `network.unix_sockets` no es una solución validada para este ejecutor Linux. La sintaxis aceptada de una configuración no prueba el acceso efectivo ni la compatibilidad con Wayland. [Notas del proxy](https://github.com/openai/codex/blob/rust-v0.167.0/codex-rs/network-proxy/README.md#platform-notes), [documentación de permisos](https://learn.chatgpt.com/docs/permissions).

Para volver a probar una futura integración soportada: comprobar sockets desde el ejecutor, abrir Alacritty y guardar un PNG real. Hasta que pase esa secuencia, conserva la vía explícita iniciada por el usuario.

## Comandos nativos y Ctrl+C

Declara `interrupt_after` en el paso de un programa infinito; es un intervalo interno, no un argumento de ejecución. El helper `terminal_step.py` ejecuta el comando sin modificarlo en una PTY y escribe el byte VINTR de Ctrl+C. El manifiesto conserva si se envió la interrupción y si fue necesaria una terminación adicional; una escalada no cuenta como Ctrl+C correcto. Los procesos del helper heredan el mismo contexto desde el que el usuario inició el lote.

El informe usa pies como «Compilación del ejercicio 2.» y «Resultado del ejercicio 2.»; la procedencia de las capturas y los tiempos quedan en los registros.
