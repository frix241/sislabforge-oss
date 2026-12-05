# SisLabForge por MCP

[English](mcp.en.md)

El servidor local usa **stdio**. No abre puertos ni requiere Rust. Desde este repositorio o el kit portable, instala sus dependencias con Python 3.11 o posterior:

```sh
python3 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install -r scripts/requirements-mcp.txt
```

Para **leer guías PDF**, instala Poppler (`pdftotext` debe estar en el `PATH` del cliente MCP). DOCX, Markdown y texto UTF-8 no requieren programas adicionales. La exportación de informes sigue en la CLI/TUI; para **exportar** PDF se usa LibreOffice, no Poppler.

## Configuración

Usa rutas absolutas para el intérprete, el lanzador y `--workspace`, de modo que el cliente pueda arrancar desde cualquier directorio. `--workspace` es obligatorio y el directorio ya debe existir. Elige como raíz la carpeta más pequeña que contenga las guías y prácticas que quieras compartir, no todo tu directorio personal.

**Codex CLI**

```sh
codex mcp add sislabforge -- /ruta/SisLabForge/.venv-mcp/bin/python /ruta/SisLabForge/scripts/labforge_mcp.py --workspace /ruta/Labs
```

**Claude Desktop**

Añade la entrada `sislabforge` a `mcpServers` en `claude_desktop_config.json` (Configuración → Desarrollador → Editar configuración) y reinicia el cliente:

```json
{
  "mcpServers": {
    "sislabforge": {
      "command": "/ruta/SisLabForge/.venv-mcp/bin/python",
      "args": [
        "/ruta/SisLabForge/scripts/labforge_mcp.py",
        "--workspace",
        "/ruta/Labs"
      ]
    }
  }
}
```

En Windows, usa `.venv-mcp\Scripts\python.exe` y duplica las barras invertidas de las rutas en JSON. Si el cliente no hereda el `PATH` de tu terminal, configura su entorno para que también encuentre `pdftotext`.

## De la guía a la validación

Con `guías/Lab08.pdf` dentro de la raíz, llama a estas herramientas desde el cliente:

| Herramienta | Argumentos de ejemplo | Resultado |
|---|---|---|
| `read_guide` | `{"path":"guías/Lab08.pdf","limit":6000}` | Texto; si `next_offset` no es `null`, pásalo como `offset` para leer la página siguiente. Los límites cuentan caracteres, no páginas del PDF. |
| `analyze_tables` | `{"path":"guías/resultados.xlsx","index":0,"limit":25}` | Encabezados, celdas, dimensiones y filas con ancho irregular. Consulta `next_row_offset` para seguir. |
| `init_lab` | `{"directory":"SO/Lab08","guide":"guías/Lab08.pdf","language":"python","title":"Práctica 08","profile":"generic"}` | Crea el informe inicial en un directorio nuevo, copia la guía y guarda su texto extraído. Si la extracción falla, no crea la práctica. |
| `list_labs` | `{"directory":"SO"}` | Busca `lab.json5` en `SO` y sus subcarpetas inmediatas. |
| `inspect_lab` | `{"directory":"SO/Lab08"}` | Metadatos, secciones y cobertura declarada. |
| `inventory` | `{}` | Plantillas y perfiles incluidos en la instalación. |
| `validate_lab` | `{"directory":"SO/Lab08","mode":"draft"}` | Errores y avisos de borrador. Usa `"final"` para exigir datos, secciones, cobertura y evidencia pendientes. |

La práctica recién creada es un borrador, no una solución. Completa `lab.json5` y registra ejecuciones desde la CLI/TUI siguiendo la skill. MCP no ejecuta fish, no captura terminales, no escribe manifiestos de evidencia ni exporta entregas. Validar comprueba estructura y evidencias registradas; no certifica que las soluciones sean correctas.

Las rutas de las herramientas son relativas al workspace. Se rechazan las rutas absolutas de herramientas y los destinos externos, incluidos los de enlaces simbólicos. Al validar, también se rechazan guías, bloques, artefactos, manifiestos y archivos hasheados fuera de la raíz, incluso si una ejecución previa de la CLI los admitía (por ejemplo, un perfil de captura instalado fuera del workspace). La raíz limita el acceso del servidor a los laboratorios; no es un sandbox del sistema operativo. No compartas esa carpeta con procesos no confiables. `inventory` consulta únicamente los recursos incluidos en la instalación.

## Perfiles y plantillas

- `generic`: no exige campos institucionales ni cuatro tablas. Usa `locale: "es"` o `"en"` y, si quieres, `sections: [{"id":"resultados","title":"Resultados"}]` para sustituir las secciones iniciales. El orden de la lista es el orden del documento. El idioma selecciona rótulos, no traduce contenido.
- `lab07-estudiante`: perfil en español de cuatro tablas; usa la plantilla abierta de SisLabForge o un DOCX compatible.
- `template` es opcional y se indica como ruta a un DOCX relativo al workspace. En `generic`, se conserva el contenido existente de la plantilla y se agrega el informe al final con sus estilos de títulos. No se rellenan marcadores. Sin plantilla se usa un documento en blanco.

Desde la CLI, `python3 scripts/labforge.py init MiLab --profile generic --locale es --title "Mi práctica"` crea el manifiesto. Edita `secciones` en `MiLab/lab.json5` para personalizarlo; exporta con `python3 scripts/labforge.py render MiLab/lab.json5 --format docx`.

## Analizar tablas

`analyze_tables` cuenta `index` desde cero: una tabla por CSV/TSV, una por hoja XLSX, tablas nativas de primer nivel en DOCX, tablas delimitadas con `|` en Markdown y tablas con cuadrícula detectable en PDFs digitales. No hace OCR. En documentos con celdas combinadas, revisa los encabezados y las celdas vacías contra el original. XLSX devuelve los valores guardados, no ejecuta fórmulas; sin valor guardado la celda queda vacía. Para archivos sin encabezado usa `first_row_header: false` (Markdown ya declara su encabezado).

Usa `index + 1` para consultar la siguiente tabla hasta `found: false`. Combina `row_offset` con `next_row_offset` para recuperar todas las filas. Tras revisar los encabezados y anchos, puedes incluir los datos como un bloque `{"tipo":"tabla","headers":["Medida","Unidad"],"rows":[["5","cm"]]}`. No se completan mediciones, encabezados ni unidades ausentes.

## Verificación desde el repositorio

```sh
.venv-mcp/bin/python -m unittest discover -s tests -p 'test_mcp.py' -v
```

Las pruebas arrancan el servidor por stdio y comprueban el flujo básico, el aislamiento del workspace y el kit portable.
