#!/usr/bin/env python3
"""Rebuild the open SisLabForge student DOCX template from source."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, RGBColor

ROOT = Path(__file__).resolve().parents[1]


def main():
    doc = Document()
    doc.core_properties.author = 'SisLabForge contributors'
    doc.core_properties.title = 'SisLabForge — formato estudiante'
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin = section.right_margin = Cm(1.905)
    header = section.header.add_table(rows=1, cols=2, width=Cm(17.19))
    header.columns[0].width = Cm(2)
    header.cell(0, 0).paragraphs[0].add_run().add_picture(
        str(ROOT / 'assets/brand/sislabforge.png'), width=Cm(1.15)
    )
    wordmark = header.cell(0, 1).paragraphs[0].add_run('SisLabForge')
    wordmark.bold = True
    wordmark.font.color.rgb = RGBColor.from_string('9C4824')
    title = doc.add_heading('Informe de laboratorio', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph('(formato estudiante)').alignment = WD_ALIGN_PARAGRAPH.CENTER

    info = doc.add_table(rows=7, cols=6)
    info.style = 'Table Grid'
    info.cell(0, 0).merge(info.cell(0, 5)).text = 'INFORMACIÓN BÁSICA'
    for row, col, label in (
        (1, 0, 'Asignatura'), (2, 0, 'Título'), (3, 0, 'Práctica'),
        (3, 2, 'Periodo'), (3, 4, 'Semestre'), (4, 0, 'Fecha'), (4, 2, 'Hora'),
    ):
        info.cell(row, col).text = label
    for row, col in ((1, 1), (2, 1), (4, 3), (5, 0), (6, 0)):
        info.cell(row, col).merge(info.cell(row, 5))
    doc.add_table(rows=5, cols=1).cell(0, 0).text = 'SOLUCIÓN Y RESULTADOS'
    doc.add_table(rows=2, cols=1).cell(0, 0).text = 'RETROALIMENTACIÓN'
    doc.add_table(rows=2, cols=1).cell(0, 0).text = 'REFERENCIAS'
    doc.save(ROOT / 'assets/templates/estudiante.docx')


if __name__ == '__main__':
    main()
