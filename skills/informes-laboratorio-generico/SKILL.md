---
name: informes-laboratorio-generico
description: Analiza una guía y genera un informe completo con SisLabForge para cualquier curso o lenguaje. Consulta estilo y assets disponibles, ejecuta soluciones, obtiene evidencias reales en Alacritty/fish y produce DOCX/PDF con el perfil estudiante de Lab07.
---

# Informes de laboratorio con SisLabForge

Esta instrucción funciona como un procedimiento para un asistente de cualquier proveedor. Requiere acceso a archivos y ejecución de comandos para completar la entrega. No depende de una API de IA, de herramientas de Codex, de agentes secundarios ni de una función especial de «skills». Si tu entorno no descubre skills, lee este archivo como instrucciones y abre las referencias enlazadas cuando corresponda. Si solo dispones de conversación, solicita al usuario los archivos o resultados de los comandos necesarios y distingue claramente lo preparado de lo ejecutado. La calidad debe comprobarse; la independencia del proveedor no garantiza idénticos resultados en todos los modelos.

El objetivo es una entrega que cubra la guía y explique resultados comprobados, con la presentación de Lab07. Ese ejemplo fija el estilo; el curso, lenguaje, ejercicios y contenido los define la práctica actual.

## 1. Preparar e identificar los recursos

Localiza la raíz que contiene `scripts/labforge.py` y `assets/` (`Cargo.toml` solo está en la distribución con código fuente). La implementación se mantiene en `scripts/sislabforge_runtime/`; conserva los lanzadores públicos de `scripts/` para los laboratorios existentes. Usa el motor Python como interfaz común: todos los comandos siguientes son subcomandos de `python3 /ruta/a/sislabforge/scripts/labforge.py`. Ejecuta `--help` si una opción no coincide con esta guía. Las rutas con espacios se pasan como un solo argumento entre comillas.

Ejecuta `doctor` para conocer dependencias e `inventory` para obtener los assets reales y sus capacidades. Un binario instalado de otro proyecto no sustituye la comprobación de esa raíz. Lee [selección de estilo y assets](references/seleccion-estilo-assets.md) antes de proponer opciones.

Lee guía, rúbrica y archivos existentes. `extract archivo.pdf` o `extract archivo.docx` incluye texto en tablas. Comprueba visualmente fórmulas y diagramas que la extracción omita. Conserva los originales. Termina esta fase con una lista completa de entradas, recursos disponibles y datos pendientes.

## 2. Consultar las decisiones que faltan

Pregunta primero qué laboratorio se va a trabajar si todavía no se ha indicado, y qué guía corresponde. El iniciador `python3 iniciar.py` del kit puede recoger esas respuestas y preparar el proyecto. Antes de maquetar, pregunta por preferencias que no estén ya resueltas. Agrupa las preguntas en un mensaje breve:

- **Estilo y detalle:** «¿Usamos el estilo estudiante de Lab07 con análisis por ejercicio, o tienes otra plantilla/referencia? ¿Prefieres desarrollo completo o una versión más breve que cubra toda la rúbrica?»
- **Recursos:** «¿Usamos la plantilla y el perfil de captura disponibles, o prefieres tus propios archivos?»
- **Presentación:** solicita únicamente los campos personales o de entrega que falten en la guía y en el contexto. No deduzcas CUI, grupo, nombres ni fechas de otros informes.

No repitas preguntas que el usuario ya respondió. Registra las respuestas y su procedencia en `workflow.brief`. Mientras esperas preferencias opcionales, puedes leer la guía y verificar código. Si una elección cambia la plantilla o el contenido exigido, deja pendiente esa decisión y sigue con lo independiente.

Ofrece solamente recursos y ajustes que el inventario confirma. Explica cuándo una petición exige preparar una plantilla compatible o adaptar y probar el renderizador. No presentes una opción solicitada como si ya estuviera implementada.

## 3. Planificar la cobertura

Lee [el contrato de datos](references/datos.md). Ubica primero la carpeta del curso y después la práctica: por ejemplo `Labs/SO/Lab08` o `Labs/MN/Lab07`. El iniciador consulta `workspace.json` y permite confirmar la carpeta del curso. Si ya hay trabajo, consérvalo y continúa el proyecto sin sobrescribir entregas anteriores. Crea la estructura que necesite el lenguaje dentro de `CURSO/LabNN/src`, sus evidencias dentro de `CURSO/LabNN/evidencias` y los informes dentro de `CURSO/LabNN/entrega`. El motor resuelve por defecto la salida desde el directorio de `lab.json5`, independientemente del directorio de lanzamiento.

Crea `lab.json5` con `init DIRECTORIO --guide GUIA --language LENGUAJE --title TITULO`, o continúa el archivo existente. Cada ruta del informe se resuelve desde el directorio de ese archivo; `cwd` afecta solo a la ejecución.

Incluye en `workflow.coverage` cada ejercicio, problema, pregunta y criterio de la rúbrica, con un ID estable, requisito, artefactos y estado `pending`/`done`. Identifica cuáles necesitan código, mediciones, gráficas, captura o solo explicación. Termina cuando todos los requisitos estén representados, sin sustituir la práctica por una lista fija de 20 ejercicios.

## 4. Resolver, ejecutar y comprobar

Lee [ejecución y recuperación](references/ejecucion.md). Implementa las soluciones en el lenguaje pedido. Los comandos declarados en `workflow.tasks` usan fish. Cada tarea indica fuentes, comando, directorio, límite de tiempo y salidas esperadas. Para sesiones con compilación y ejecución, declara `steps`: cada paso muestra y ejecuta la orden de la guía, con su directorio y los argumentos que esta indique. Para los programas infinitos usa `interrupt_after` como control interno del coordinador: envía Ctrl+C al proceso en una PTY, conservando el comando nativo sin `timeout`, `stdbuf`, redirecciones ni paginadores añadidos. Declara `capture_compilation: true` y `capture_pages: false` cuando se pidan capturas separadas de compilación y resultado sin mostrar órdenes de lectura de logs. El coordinador del informe queda fuera de la ventana capturada. Un programa Python sí muestra su orden `python3`, porque es la solución real. Ejecuta `run LAB --task ID` y revisa su estado y sus archivos antes de usar resultados.

Las capturas se obtienen de Alacritty con la configuración del usuario y el perfil legible seleccionado. Esa procedencia se registra en los manifiestos; en el informe los pies describen únicamente el ejercicio y su resultado, sin mencionar terminal, shell, prompt ni calificarlas como «reales». En COSMIC usa el portal `cosmic-screenshot` y selecciona la ventana de Alacritty; consulta [acceso al escritorio](references/acceso-cosmic.md) si la sesión del asistente no puede conectarse. Si el agente recibe `EPERM` al conectar al escritorio pero la prueba desde Alacritty del usuario conecta, prepara una sesión finita con `capture-session` para que el usuario la inicie desde su terminal gráfica. Esa utilidad abre las terminales, conserva manifiestos y reanuda capturas vigentes; la selección del portal COSMIC sigue siendo del usuario. Configura `workflow.capture_finalize` solo con la orden local que actualiza el informe de esa práctica, y muestra esa orden en el plan antes de ejecutarla. Consulta la misma referencia de acceso para opciones y criterios de cierre. Registra logs completos; las imágenes por páginas son capturas reales del log mostrado en terminal. Una ilustración de código o una imagen dibujada desde texto no acredita ejecución. Si cambia una fuente, dato o perfil, repite la tarea afectada.

Comprueba los resultados con un criterio independiente pertinente: propiedades matemáticas, solución conocida, invariantes, pruebas o una implementación alternativa. La ausencia de errores de ejecución no demuestra corrección. Documenta las erratas de la guía y las adaptaciones necesarias. Marca `done` cuando existan la solución y la evidencia exigida, no al terminar de escribir el código.

## 5. Redactar con calidad y economía

Lee [contenido y control de calidad](references/contenido-calidad.md) y [el perfil de presentación](references/estilo-estudiante.md). Sigue las secciones de la guía o de la plantilla elegida; no inventes ejercicios para llenar una sección.

Cada ejercicio debe comenzar con el enunciado copiado literalmente de la guía, con su numeración, datos, restricciones y notas pertinentes; conserva su redacción y separa las aclaraciones propias. Después incluye procedimiento/código pertinente, resultado observado con condiciones, evidencia y análisis. Para Métodos Numéricos selecciona `workflow.code_style: "mn-gray"`: código editable con fondo gris, sin marco ni imagen. Para otros cursos usa por defecto `"clean-image"`: ilustraciones limpias de código con Pygments, tipo Carbon; consulta la preferencia del usuario. El estilo se determina por la asignatura, no por el lenguaje: Octave en otro curso no obliga al estilo de MN. Una imagen de código nunca sustituye una captura real de ejecución. Relaciona los objetivos con los resultados y las conclusiones. Los números salen de artefactos actuales. Copia también cada pregunta del cuestionario literalmente y escribe inmediatamente debajo una respuesta explicada que cubra lo preguntado, con fundamento y evidencia cuando exista. Si pide experiencia personal, utiliza las observaciones aportadas por el estudiante; cuando el usuario solicite una explicación técnica basada en las ejecuciones, respóndela con esos datos sin atribuirle vivencias inventadas. Solicita únicamente las observaciones imprescindibles que falten para una afirmación personal. Registra también las restricciones del entorno de captura y verifica que la evidencia procede del entorno admitido. Las referencias se verifican y se citan en el texto; el informe de ejemplo no prueba afirmaciones de otra práctica.

Genera los formatos nativos desde el mismo `lab.json5`. Conserva la jerarquía, los nombres de campo y las etiquetas del informe. Los formatos nativos producen el archivo fuente y un PDF con el sufijo del formato, por ejemplo `lab08.typst.pdf`.

Presenta los comandos de compilación y ejecución en bloques `tipo: "comandos"`: texto editable Courier New, fondo gris y borde fino como MN/Lab07. El código fuente conserva el estilo elegido para su curso. Las duraciones, códigos de salida y acciones del coordinador permanecen en los registros; la redacción del informe se centra en los resultados del ejercicio.

Deja el contenido de retroalimentación general vacío (`retroalimentacion: ""`). Conserva su espacio en la plantilla sin texto de relleno, avisos de pendiente ni comentarios técnicos.

Trabaja por bloques: verifica primero un ejercicio representativo y su maquetación; aplica después el patrón al resto. Reutiliza funciones, datos y tablas de resultados. Evita repetir el mismo código o explicación en varias secciones. Guarda el progreso en archivos para poder continuar sin cargar todo el proyecto en el contexto. «Optimizado» significa menos repetición y trabajo innecesario, conservando toda la cobertura.

## 6. Generar y revisar la entrega

Ejecuta `validate LAB` durante el trabajo y `validate LAB --final` al cerrar. Para producir ambos documentos: `render LAB --out SALIDA --format both`. El PDF DOCX se exporta desde el mismo DOCX mediante LibreOffice. Para los formatos nativos `md`, `html`, `latex`, `typst` y `epub`, usa las plantillas estudiante correspondientes y genera su PDF con `assets/templates/estudiante.typ`; conserva el mismo contenido, portada y jerarquía. No alteres el flujo DOCX existente al extender formatos.

Un borrador se genera con `--draft`, se identifica como tal y declara lo pendiente. Los archivos ausentes o evidencias fallidas siguen siendo errores: corrígelos o prepara una copia de borrador con avisos visibles en lugar de figuras pendientes; no desactives la validación ni sustituyas capturas por imágenes ficticias.

Revisa las páginas renderizadas: encabezado, etiquetas, tablas, código, fórmulas, capturas, pies, referencias y saltos. Revisa la legibilidad al tamaño de impresión, no solo el tamaño del PNG. Comprueba que la numeración citada coincide después de insertar figuras y páginas adicionales. El perfil de Lab07 no exige exactamente 32 páginas ni 31 imágenes.

Termina solo con cobertura revisada, resultados respaldados, DOCX y PDF existentes y revisión visual realizada. Si falta una condición, entrega lo útil con estado explícito y un comando reproducible para continuar. La respuesta final enlaza archivos reales, resume verificaciones y enumera pendientes; nunca afirma compatibilidad con un proveedor o una exportación que no se probó.

## Uso desde otro modelo

Para dar esta tarea a DeepSeek u otro asistente, usa [el prompt portable](references/prompt-portable.md). En modelos con herramientas distintas, sustituye «ejecuta un comando» por la herramienta de terminal disponible y «lee un archivo» por su mecanismo de lectura. El procedimiento y los criterios de entrega permanecen iguales. La TUI es opcional; el motor CLI basta.
