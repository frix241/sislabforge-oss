<p align="center">
  <img src="assets/brand/sislabforge.svg" width="116" alt="SisLabForge logo">
</p>
<h1 align="center">SisLabForge</h1>
<p align="center">Turn guides, tables, and evidence into repeatable reports.</p>
<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#connect-an-mcp-client">MCP setup</a> ·
  <a href="https://github.com/frix241/sislabforge-oss/releases/latest">Download</a> ·
  <a href="LICENSE">MIT</a> ·
  <a href="#español">Español</a>
</p>

SisLabForge is an open-source toolkit for technical reports, lab work, and recurring documentation. Start with a guide or a blank report, choose your own sections, add tables and evidence, and generate a document you can review and edit. The same workflow works for a classroom lab, a research experiment, or a team's recurring test report.

## Terminal interface

![SisLabForge terminal dashboard with project files, actions, and report status](assets/previews/inicio.svg)

*Design preview of the terminal interface. It is not evidence from a lab run.*

## Choose your workflow

| Interface | What it does |
| --- | --- |
| **Python CLI** | Creates report workspaces, runs defined tasks, records evidence, and exports editable DOCX or PDF. No Rust or AI client required. |
| **Local MCP server** | Lets a compatible assistant read guides, analyze tables, initialize a report, and check its structure and evidence. It does not run commands or export files. |
| **Rust terminal UI** | Lets you navigate project files and run local report actions interactively. Build it from source if you want a terminal dashboard. |

## Quick start

Use Python **3.11 or later**. Install Poppler only if you need to extract PDF guide text; install LibreOffice only if you need to export a DOCX-based PDF.

```sh
git clone https://github.com/frix241/sislabforge-oss.git
cd sislabforge-oss
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r scripts/requirements.txt

python scripts/labforge.py init reports/demo --guide examples/python/guia.md \
  --profile generic --locale en --title 'Demo report'
python scripts/labforge.py render reports/demo/lab.json5 --format docx --draft
```

Open `reports/demo/entrega/lab.docx` to review the draft. Edit `reports/demo/lab.json5` to add your findings, measurements, and evidence. Before delivering, validate and export without `--draft`:

```sh
python scripts/labforge.py validate reports/demo/lab.json5 --final
python scripts/labforge.py render reports/demo/lab.json5 --format docx
```

Final validation checks required sections, coverage, and recorded evidence. It cannot tell you whether your conclusions are correct. Use `--format both` in the render command to export DOCX and PDF together when LibreOffice is installed.

## Adapt the report to your format

- **Use your own structure.** The `generic` profile does not require any institution-specific fields. Edit `secciones` in `lab.json5` to choose section names and order. Use `--locale en` or `--locale es` to set generated labels. This does not translate your content.
- **Use your own branding.** Add `--template path/to/template.docx` to the render command. With the generic profile, SisLabForge appends your report to the existing content and uses the template's heading styles; it does not fill placeholders. The bundled `lab07-estudiante` profile is a separate option for a four-table student layout.
- **Reuse tables from your sources.** The MCP table analyzer reads CSV, TSV, XLSX worksheets, Markdown pipe tables, native DOCX tables, and detectable grid tables in digital PDFs. It returns headers, cells, row counts, and uneven rows for review. It does not perform OCR or recalculate spreadsheet formulas.

After checking headers and units against the source, add a table block to the relevant section in `lab.json5`. For example:

```json
{
  "tipo": "tabla",
  "headers": ["Metric", "Value", "Unit"],
  "rows": [["Median response time", "42", "ms"]]
}
```

## Connect an MCP client

Use the [English setup guide](docs/mcp.en.md) to connect Codex CLI or Claude Desktop. The server runs locally over stdio and requires an existing `--workspace`. Point it to the smallest directory containing the guides, tables, and reports you want the client to access.

For example, if `guides/test-plan.md` and `data/measurements.csv` are inside that workspace, ask your assistant:

> Read `guides/test-plan.md` and analyze the headers and units in `data/measurements.csv`. Initialize `reports/test-run` as a generic English report. List what is missing before final validation. Do not invent measurements or execution evidence.

The client can call `read_guide`, `analyze_tables`, `init_lab`, and `validate_lab` for those steps. Review the report and add the findings before exporting with the local CLI or TUI. If you use an assistant without MCP, the repository includes a [portable report procedure](skills/informes-laboratorio-generico/SKILL.md) and [prompt](skills/informes-laboratorio-generico/references/prompt-portable.md) in Spanish.

> [!NOTE]
> The workspace restricts where the MCP server can access report inputs. It is not an operating-system sandbox and does not control what your AI client sends to its provider.

## Build the terminal UI

On Linux, install `pkg-config` and the OpenSSL development headers before compiling (for example, `libssl-dev` on Debian and Ubuntu).

```sh
cargo build --locked --release
./target/release/sislabforge
```

For a Python-only download, get the portable kit from [GitHub Releases](https://github.com/frix241/sislabforge-oss/releases/latest). It includes the CLI, MCP server, examples, templates, and assistant procedure. The Rust terminal UI is not included in the portable release archive.

## Documentation

- [MCP setup and tool examples](docs/mcp.en.md)
- [Installation and dependencies](docs/install.md)
- [CLI reference](docs/cli.md) and [terminal UI guide](docs/tui.md)
- [Python example](examples/python/lab.json5) and [Octave example](examples/octave/lab.json5)

## Español

SisLabForge automatiza la preparación de informes técnicos con tus propias guías, tablas, evidencias y plantillas DOCX. No depende de una universidad ni de un proveedor de IA.

Sigue el [inicio rápido](#quick-start) y cambia `--locale en` por `--locale es` para generar rótulos en español. MCP puede leer insumos, preparar el proyecto y validar lo pendiente; para ejecutar tareas o exportar, usa la CLI o la interfaz de terminal local.

- [Configurar MCP en Codex o Claude Desktop](docs/mcp.md)
- [Consultar el manual](docs/README.md)
- [Descargar el kit portable](https://github.com/frix241/sislabforge-oss/releases/latest)
