#!/usr/bin/env python3
"""SisLabForge MCP server over stdio, scoped to an explicit workspace."""
import argparse
from itertools import chain
import os
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

import labforge
from sislabforge_runtime.guide_tables import EXTENSIONS, analyze


class Section(BaseModel):
    id: str
    title: str


class OutsideWorkspace(ValueError):
    pass


class Workspace:
    def __init__(self, root: Path):
        self.root = root.resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError('--workspace debe indicar un directorio existente.')

    def confine(self, path: Path) -> Path:
        try:
            resolved = path.resolve()
        except (OSError, RuntimeError) as error:
            raise OutsideWorkspace(f'No se puede resolver la ruta: {path}') from error
        if not resolved.is_relative_to(self.root):
            raise OutsideWorkspace(f'Ruta fuera del workspace: {path}')
        return resolved

    def relative(self, value: str) -> Path:
        path = Path(value)
        if path.anchor:
            raise ValueError(f'Se requiere una ruta relativa al workspace: {value}')
        return self.root / path

    def manifest(self, directory: Path) -> Path:
        path = self.confine(directory / 'lab.json5')
        if not path.is_file():
            raise ValueError(f'No se encuentra lab.json5 en {directory.relative_to(self.root)}.')
        return path

    def guide(self, value: str) -> Path:
        path = self.confine(self.relative(value))
        if not path.is_file():
            raise ValueError(f'No se encuentra la guía: {value}')
        if path.suffix.lower() not in {'.pdf', '.docx', '.md', '.markdown', '.txt', '.text'}:
            raise ValueError('La guía debe ser PDF, DOCX, Markdown o texto UTF-8 (.txt, .text).')
        return path


def create_server(workspace: Workspace) -> FastMCP:
    server = FastMCP('SisLabForge')

    @server.tool()
    def list_labs(directory: str = '.') -> dict[str, Any]:
        """Encuentra prácticas en la carpeta relativa indicada y en sus subcarpetas inmediatas."""
        base = workspace.confine(workspace.relative(directory))
        labs = []
        for candidate in chain((base,), sorted(base.iterdir())):
            try:
                folder = workspace.confine(candidate)
                if folder.is_dir() and workspace.confine(folder / 'lab.json5').is_file():
                    labs.append(candidate.relative_to(workspace.root).as_posix())
            except OutsideWorkspace:
                continue
        return {'labs': labs}

    @server.tool()
    def inspect_lab(directory: str) -> dict[str, Any]:
        """Lee metadatos, secciones y cobertura de una práctica indicada por su carpeta relativa."""
        base = workspace.confine(workspace.relative(directory))
        report = labforge.load(workspace.manifest(base))
        workflow = report.get('workflow', {})
        return {
            'meta': report.get('meta', {}),
            'sections': [
                {'id': section.get('id'), 'title': section.get('titulo'),
                 'block_count': len(section.get('bloques', []))}
                for section in report.get('secciones', [])
            ],
            'guide': workflow.get('guide'),
            'language': workflow.get('language'),
            'coverage': workflow.get('coverage', []),
            'report_profile': workflow.get('report_profile', 'lab07-estudiante'),
        }

    @server.tool()
    def read_guide(
        path: str,
        offset: Annotated[int, Field(ge=0)] = 0,
        limit: Annotated[int, Field(ge=1, le=12000)] = 6000,
    ) -> dict[str, Any]:
        """Extrae texto de una guía relativa al workspace. offset y limit cuentan caracteres."""
        text = labforge.extract(workspace.guide(path))
        end = offset + limit
        return {'text': text[offset:end], 'next_offset': end if end < len(text) else None,
                'total_characters': len(text)}

    @server.tool()
    def analyze_tables(
        path: str,
        index: Annotated[int, Field(ge=0)] = 0,
        row_offset: Annotated[int, Field(ge=0)] = 0,
        limit: Annotated[int, Field(ge=1, le=100)] = 25,
        first_row_header: bool = True,
    ) -> dict[str, Any]:
        """Extract cells and dimensions from one table / Extrae las celdas y dimensiones de una tabla."""
        source = workspace.confine(workspace.relative(path))
        if not source.is_file() or source.suffix.lower() not in EXTENSIONS:
            raise ValueError('Se requiere un archivo DOCX, PDF, Markdown, CSV, TSV o XLSX / Expected a DOCX, PDF, Markdown, CSV, TSV or XLSX file.')
        return analyze(source, index, row_offset, limit, first_row_header)

    @server.tool()
    def init_lab(directory: str, guide: str | None = None, language: str = 'generic',
                 title: str | None = None,
                 profile: Literal['generic', 'lab07-estudiante'] = 'lab07-estudiante',
                 locale: Literal['es', 'en'] = 'es', sections: list[Section] | None = None,
                 template: str | None = None) -> dict[str, Any]:
        """Initialize a new lab from a report profile / Crea una práctica nueva con un perfil de informe."""
        requested = workspace.relative(directory)
        destination = workspace.confine(requested)
        if requested.is_symlink():
            raise ValueError(f'Ya existe {directory}; elige una carpeta nueva.')
        source = workspace.guide(guide) if guide is not None else None
        template_path = None
        if template is not None:
            candidate = workspace.confine(workspace.relative(template))
            if not candidate.is_file() or candidate.suffix.lower() != '.docx':
                raise ValueError('La plantilla debe ser un DOCX existente / Template must be an existing DOCX.')
            template_path = Path(os.path.relpath(candidate, destination)).as_posix()
        custom = [(section.id, section.title) for section in sections] if sections is not None else None
        path = labforge.init_lab(destination, source, language, title, new_only=True, quiet=True,
                                 profile=profile, locale=locale, sections=custom, template=template_path)
        return {'lab': path.relative_to(workspace.root).as_posix()}

    @server.tool()
    def validate_lab(directory: str, mode: Literal['draft', 'final'] = 'draft') -> dict[str, Any]:
        """Comprueba estructura, cobertura y evidencias registradas, sin ejecutar la práctica."""
        base = workspace.confine(workspace.relative(directory))
        path = workspace.manifest(base)
        errors, warnings = labforge.validate(labforge.load(path), path.parent, final=mode == 'final',
                                             path_guard=workspace.confine)
        return {'errors': errors, 'warnings': warnings}

    @server.tool()
    def inventory() -> dict[str, Any]:
        """Muestra las plantillas y perfiles incluidos en esta instalación de SisLabForge."""
        return labforge.asset_inventory()

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', required=True, type=Path)
    args = parser.parse_args()
    try:
        workspace = Workspace(args.workspace)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    create_server(workspace).run(transport='stdio')


if __name__ == '__main__':
    main()
