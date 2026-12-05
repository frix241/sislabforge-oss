# Formato estudiante y perfil visual

La plantilla de SisLabForge es un DOCX abierto en A4 con encabezado propio, información básica tabulada y acentos cobrizos (`9C4824`). El renderizador usa Times New Roman para el texto editable. También puedes usar un DOCX compatible para conservar tu identidad visual.

Preserva las cuatro tablas: información básica; solución y resultados; retroalimentación general; referencias y bibliografía. En resultados, utiliza las filas de resueltos, propuestos, cuestionario y conclusiones. El texto largo debe fluir entre páginas: quitar alturas exactas y restricciones de corte en las filas exteriores, conservar unidos los encabezados y sus párrafos siguientes y repetir las cabeceras de tablas de datos.

Para cada ejercicio: enunciado, código pertinente, resultados medidos, captura o figura cuando corresponda y análisis causal. El análisis explica qué ocurrió y qué implica, en lugar de repetir la salida. Añade figuras comparativas solo si ayudan a responder la guía. Numera figuras y tablas automáticamente, cita sus números en el texto cuando sea útil y usa pies descriptivos que indiquen la procedencia real.

La plantilla no fija una cantidad de ejercicios, imágenes ni páginas. Adapta el contenido a la práctica actual y corrige etiquetas partidas, imágenes ilegibles y desbordamientos.

Las referencias usan IEEE, con citas `[1]` en el texto. La bibliografía debe respaldar la explicación de esa práctica, no reproducir la del laboratorio de interpolación.

Para Métodos Numéricos, el código usa Times New Roman editable sobre fondo gris sin marco; para otros cursos se generan imágenes de código con Pygments. Los pies de figura separan el número en negrita del texto en cursiva. La barra de solución y resultados queda en la primera fila de contenido.

Los comandos de compilación y ejecución usan bloques `tipo: "comandos"`, independientes del estilo del código fuente. Describe el ejercicio o resultado en los pies de captura; los detalles de procedencia se conservan en los registros.


HTML y Typst usan las plantillas `assets/templates/estudiante.css` y `assets/templates/estudiante.typ` con la marca de SisLabForge. Mantén las etiquetas de portada y la jerarquía de secciones al cambiar de formato. Instala Times New Roman si necesitas esa fuente: el renderizador de Typst puede recurrir a una alternativa del sistema.

## Capturas recortadas, escala uniforme y bordes

El perfil elegido conserva los píxeles de las capturas de Alacritty y recorta el espacio vacío exterior, dejando 14 px de margen. `scripts/labforge.py` aplica `crop_terminal_content` después de capturar, también en compilación y páginas. Comprueba que permanezcan completos el comando, la salida y el prompt; conserva la imagen si no se puede identificar el fondo con confianza.

En el documento, todas las capturas de una misma sesión deben usar la misma relación centímetros/píxel para mantener igual tamaño de letra. Calcula una sola escala `s = min(2.54/150, ancho_util/w_i, alto_util/h_i)` para el conjunto; incluye en ese mínimo los límites de todas las capturas. Usa como punto de partida 150 píxeles por pulgada y un alto máximo de 19 cm, ajustando el conjunto si la impresión resulta ilegible. Asigna a cada bloque `figura` su `width_cm = w_i * s`, conservando la proporción. Una captura corta ocupa menos espacio que una larga. Si una salida exige reducir demasiado el texto, distribúyela en páginas de capturas a la misma escala y conserva el log completo.

Activa `workflow.image_border: true` para añadir un borde gris `808080` de 0,5 pt a las imágenes del contenido. El borde pertenece al DOCX; los archivos de evidencia mantienen sus píxeles.

Para aplicar el recorte a evidencias existentes, verifica primero sus manifiestos y hashes; guarda originales y manifiestos en un histórico. Registra la transformación, su procedencia y los hashes nuevos de las imágenes modificadas, conservando los datos de ejecución. Regenera DOCX y PDF desde esas capturas y revisa páginas con imágenes cortas y largas, bordes, pies y legibilidad. Comprueba que `ancho_cm/ancho_px` coincida entre capturas y que las imágenes vigentes estén incrustadas en el DOCX.
