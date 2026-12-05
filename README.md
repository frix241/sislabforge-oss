<p align="center">
  <img src="assets/brand/sislabforge.svg" width="116" alt="SisLabForge logo">
</p>
<h1 align="center">SisLabForge</h1>
<p align="center">Open-source report automation for your guides, tables, and evidence.</p>
<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/mcp.en.md">MCP setup</a> ·
  <a href="LICENSE">MIT</a> ·
  <a href="#español">Español</a>
</p>

Turn a guide into a report workspace with your own sections and a DOCX template. SisLabForge is useful for technical reports, lab work, and repeatable documentation without tying you to a specific school or AI provider.

- **Read your inputs:** the MCP server extracts guide text and analyzes tables in DOCX, digital PDF, Markdown, CSV, TSV, and XLSX. Scans need OCR first.
- **Build your report:** use the generic profile in English or Spanish, pick your sections, and optionally start from your own DOCX. A four-table student layout is also available.
- **Review and deliver:** MCP prepares the workspace and checks structure and evidence. The local CLI/TUI runs tasks, records evidence, and exports reports. MCP does not execute tasks or export files.

## Quick start

Requires Python 3.11+. Install Poppler to read PDF guides and LibreOffice to export PDF. You do not need Rust to use the Python CLI or MCP.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r scripts/requirements.txt
python scripts/labforge.py init reports/demo --guide examples/python/guia.md \
  --profile generic --locale en --title 'Demo report'
python scripts/labforge.py render reports/demo/lab.json5 --format docx --draft
```

Edit `reports/demo/lab.json5` to add your findings and evidence before final validation. The language option changes labels, not your source content. See [MCP setup for Codex and Claude Desktop](docs/mcp.en.md) or [CLI and TUI setup](docs/install.md).

## Español

SisLabForge es una herramienta **open source** para preparar informes técnicos, prácticas y documentación recurrente. Usa tus propias guías y tablas, define secciones y aplica tu plantilla DOCX, sin depender de una universidad ni de un proveedor de IA.

- **Lee tus insumos:** el servidor MCP extrae texto y analiza tablas de DOCX, PDF digital, Markdown, CSV, TSV y XLSX. Los escaneos necesitan OCR previo.
- **Arma tu informe:** el perfil genérico admite rótulos en español o inglés, secciones personalizadas y una plantilla DOCX propia. También hay un formato estudiante de cuatro tablas.
- **Revisa y entrega:** MCP prepara el proyecto y comprueba estructura y evidencias. Ejecuta actividades, registra evidencias y exporta con la CLI/TUI local, no desde MCP.

Para empezar, sigue [Quick start](#quick-start) y cambia `--locale en` por `--locale es`. Edita `lab.json5` antes de validar la entrega. Consulta [la conexión MCP para Codex y Claude Desktop](docs/mcp.md), [el manual](docs/README.md) y [la licencia MIT](LICENSE).

## Terminal interface / Interfaz de terminal

![SisLabForge terminal dashboard design preview](assets/previews/inicio.svg)

Design preview exported from Ratatui, not evidence of a lab run. / Vista de diseño exportada desde Ratatui, no evidencia de ejecución.

On Linux, the Rust build needs `pkg-config` and OpenSSL development headers. / En Linux, la compilación Rust requiere `pkg-config` y los encabezados de OpenSSL.

```sh
cargo build --release
./target/release/sislabforge
```

Build a portable kit / Genera el kit portable: `python scripts/package_labkit.py ../LabForge`.

The SVG logo is in `assets/brand/`. Run `python scripts/build_student_template.py` to rebuild the student DOCX from the bundled PNG. / El logo vectorial está en `assets/brand/`. Usa el mismo comando para regenerar la plantilla estudiante.
