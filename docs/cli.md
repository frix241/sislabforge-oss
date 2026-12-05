# CLI

```sh
sislabforge --init laboratorio --guide guia.pdf --language octave --title 'Práctica'
sislabforge --input laboratorio/lab.json5 --tui
sislabforge --input laboratorio/lab.json5 --run-task e01
sislabforge --input laboratorio/lab.json5 --validate
sislabforge --input laboratorio/lab.json5 --format both --out entrega
sislabforge --input laboratorio/lab.json5 --format both --out borrador --draft
```

`--template` permite usar una copia compatible de la plantilla estudiante. Todas las rutas del contenido se resuelven desde `lab.json5`. `--dry-run` valida sin generar. Se regenera el documento para incluir cambios de fuentes, plantillas y evidencias; `--no-cache` se acepta por compatibilidad.

`--batch directorio --format both --out salida` recorre JSON5 y conserva la estructura relativa para evitar colisiones de nombres. Los errores se propagan al código de salida. Usa `--help` para las opciones de captura y plugins.

La CLI ofrece tanto el flujo DOCX/PDF heredado como adaptadores estudiante para los formatos nativos descritos abajo.

La salida predeterminada ahora es `entrega/` dentro de la práctica; puede seleccionarse otra subcarpeta con `workflow.output_dir`. Un `--out` relativo también se resuelve desde el directorio de `lab.json5`. Una ruta absoluta explícita mantiene el destino indicado.


Los formatos nativos `md`, `html`, `latex`, `typst` y `epub` usan el mismo contenido del `lab.json5` y emiten el PDF de presentación estudiante desde `assets/templates/estudiante.typ`; por ejemplo, `--format typst` produce `lab08.typ` y `lab08.typst.pdf`. HTML aplica `assets/templates/estudiante.css`; Markdown y LaTeX usan sus plantillas de la misma carpeta y EPUB reutiliza la estructura HTML. El generador DOCX y su exportación PDF anterior mantienen su flujo original. Typst debe encontrar Times New Roman para no recurrir a una fuente sustituta.

En Arch Linux, instala Times New Roman con el paquete AUR `ttf-ms-fonts` (por ejemplo, `paru -S ttf-ms-fonts`). Sin esa fuente, el PDF nativo avisa y usa Liberation Serif; el código usa Liberation Mono como sustituta de Courier New.
