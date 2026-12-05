# SisLabForge over MCP

[Español](mcp.md)

The local server uses **stdio**. It does not listen on a network port or require Rust. From this repository or the portable kit, install its dependencies with Python 3.11 or later:

```sh
python3 -m venv .venv-mcp
.venv-mcp/bin/python -m pip install -r scripts/requirements-mcp.txt
```

To **read PDF guides**, install Poppler (`pdftotext` must be on the MCP client's `PATH`). DOCX, Markdown, and UTF-8 text need no additional programs. Report export stays in the CLI/TUI; **exporting** PDF uses LibreOffice, not Poppler.

## Setup

Use absolute paths for the Python interpreter, the server script, and `--workspace` so the client can launch from any directory. `--workspace` is required and must point to an existing directory. Choose the smallest directory that contains the guides and labs you intend to share, not your entire home directory.

**Codex CLI**

```sh
codex mcp add sislabforge -- /path/to/SisLabForge/.venv-mcp/bin/python /path/to/SisLabForge/scripts/labforge_mcp.py --workspace /path/to/Labs
```

**Claude Desktop**

Add the `sislabforge` entry under `mcpServers` in `claude_desktop_config.json` (Settings → Developer → Edit Config), then restart the client:

```json
{
  "mcpServers": {
    "sislabforge": {
      "command": "/path/to/SisLabForge/.venv-mcp/bin/python",
      "args": [
        "/path/to/SisLabForge/scripts/labforge_mcp.py",
        "--workspace",
        "/path/to/Labs"
      ]
    }
  }
}
```

On Windows, use `.venv-mcp\Scripts\python.exe` and escape backslashes in JSON paths. If the client does not inherit your terminal's `PATH`, configure its environment so it can find `pdftotext`.

## From guide to validation

With `guides/Lab08.pdf` inside the workspace, call these tools from the client:

| Tool | Example arguments | Result |
|---|---|---|
| `read_guide` | `{"path":"guides/Lab08.pdf","limit":6000}` | Extracted text. Pass `next_offset` back as `offset` when it is not `null`. Limits count characters, not PDF pages. |
| `analyze_tables` | `{"path":"guides/results.xlsx","index":0,"limit":25}` | Headers, cells, dimensions, and uneven row count. Use `next_row_offset` to continue. |
| `init_lab` | `{"directory":"OS/Lab08","guide":"guides/Lab08.pdf","language":"python","title":"Lab 08","profile":"generic","locale":"en"}` | Creates an initial report in a new directory, copies the guide, and saves its extracted text. If extraction fails, it does not create the lab. |
| `list_labs` | `{"directory":"OS"}` | Looks for `lab.json5` in `OS` and its immediate subdirectories. |
| `inspect_lab` | `{"directory":"OS/Lab08"}` | Lab metadata, sections, and declared coverage. |
| `inventory` | `{}` | Templates and profiles bundled with the installation. |
| `validate_lab` | `{"directory":"OS/Lab08","mode":"draft"}` | Draft errors and warnings. Use `"final"` to enforce requirements for data, sections, coverage, and evidence. |

A new lab is a draft, not a solution. Complete `lab.json5` and record your runs from the CLI/TUI using the skill. MCP does not run fish, capture terminals, write evidence manifests, or export reports. Validation checks structure and recorded evidence; it does not establish whether the solutions are correct.

Tool paths are relative to the workspace. The server rejects absolute tool paths and destinations outside the workspace, including symlink targets. Validation also rejects guides, report blocks, artifacts, manifests, and hashed files outside the root, even if a previous CLI run accepted them (for example, a capture profile installed outside the workspace). The workspace limits the server's access to labs; it is not an operating-system sandbox. Do not share it with untrusted processes. `inventory` reads only resources bundled with the installation.

## Report profiles and templates

- `generic`: no institution-specific fields or four-table layout required. Use `locale: "en"` or `"es"` and optionally replace the starter sections with `sections: [{"id":"results","title":"Results"}]`. Sections appear in list order. Locale sets generated labels, not translations of your content.
- `lab07-estudiante`: Spanish four-table student layout; uses the open SisLabForge template or a compatible DOCX.
- `template` is an optional DOCX path relative to the workspace. With `generic`, the report is appended after the existing template content and uses its heading styles. It does not fill placeholders. Omit the template to start with a blank document.

From the CLI, run `python3 scripts/labforge.py init MyLab --profile generic --locale en --title "My lab"` to create a manifest. Customize `secciones` in `MyLab/lab.json5`, then export with `python3 scripts/labforge.py render MyLab/lab.json5 --format docx`.

## Analyze tables

`analyze_tables` uses a zero-based `index`: one table per CSV/TSV file, one per XLSX sheet, top-level native DOCX tables, Markdown pipe tables, or detectable grid tables in digital PDFs. It does not perform OCR. For merged cells, review headers and blank cells against the source. XLSX uses saved values without evaluating formulas; a missing cached result appears blank. Use `first_row_header: false` for a headerless source (Markdown declares its own header).

Request `index + 1` for the next table until `found` is false. Pass `next_row_offset` as `row_offset` to read the rest of a table. After checking headers and widths, put the extracted data in the report with a block such as `{"tipo":"tabla","headers":["Measurement","Unit"],"rows":[["5","cm"]]}`. Missing measurements, headers, and units remain missing.

## Verifying from the repository

```sh
.venv-mcp/bin/python -m unittest discover -s tests -p 'test_mcp.py' -v
```

These tests launch the server over stdio and check the basic workflow, workspace isolation, and the portable kit.
