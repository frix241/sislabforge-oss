"""Render report blocks in a four-table student DOCX or a generic document."""
from pathlib import Path
import tempfile
import subprocess
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ACCENT = '9C4824'
FONT_NAME = 'Times New Roman'

def _set_rpr_font(rpr):
    fonts = rpr.find(qn('w:rFonts'))
    if fonts is None:
        fonts = OxmlElement('w:rFonts')
        rpr.insert(0, fonts)
    for attribute in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        fonts.set(qn('w:' + attribute), FONT_NAME)
    for attribute in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
        fonts.attrib.pop(qn('w:' + attribute), None)


def set_run_font(run):
    run.font.name = FONT_NAME
    _set_rpr_font(run._element.get_or_add_rPr())


def _paragraphs(container):
    yield from getattr(container, 'paragraphs', ())
    for table in getattr(container, 'tables', ()):
        for row in table.rows:
            seen = set()
            for cell in row.cells:
                if cell._tc in seen:
                    continue
                seen.add(cell._tc)
                yield from _paragraphs(cell)


def apply_document_fonts(doc):
    normal = doc.styles['Normal']
    normal.font.name = FONT_NAME
    _set_rpr_font(normal._element.get_or_add_rPr())
    for style in doc.styles:
        try:
            style.font.name = FONT_NAME
            _set_rpr_font(style._element.get_or_add_rPr())
        except (AttributeError, KeyError, TypeError):
            pass

    styles = doc.styles.element
    defaults = styles.find(qn('w:docDefaults'))
    if defaults is None:
        defaults = OxmlElement('w:docDefaults')
        styles.insert(0, defaults)
    run_defaults = defaults.find(qn('w:rPrDefault'))
    if run_defaults is None:
        run_defaults = OxmlElement('w:rPrDefault')
        defaults.append(run_defaults)
    rpr = run_defaults.find(qn('w:rPr'))
    if rpr is None:
        rpr = OxmlElement('w:rPr')
        run_defaults.append(rpr)
    _set_rpr_font(rpr)

    parts = [doc]
    for section in doc.sections:
        parts.extend((section.header, section.footer,
                      section.first_page_header, section.first_page_footer,
                      section.even_page_header, section.even_page_footer))
    for part in parts:
        for paragraph in _paragraphs(part):
            for run in paragraph.runs:
                set_run_font(run)



def shade(element, fill):
    prop = element._tc.get_or_add_tcPr() if hasattr(element, '_tc') else element._p.get_or_add_pPr()
    for old in prop.findall(qn('w:shd')):
        prop.remove(old)
    node = OxmlElement('w:shd'); node.set(qn('w:fill'), fill); prop.append(node)


def text(container, content='', size=9.5, bold=False, color='222222', center=False, keep=False, italic=False):
    p = container.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.space_after = Pt(4); pf.line_spacing = 1.08; pf.keep_with_next = keep
    r = p.add_run(str(content)); set_run_font(r); r.font.size = Pt(size)
    r.bold = bold; r.italic = italic; r.font.color.rgb = RGBColor.from_string(color)
    return p


def clear(cell):
    for child in list(cell._tc):
        if child.tag != qn('w:tcPr'):
            cell._tc.remove(child)


def heading(container, content, level=2):
    p = text(container, content, size=12 if level == 1 else 10.5, bold=True, color='743419', keep=True)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(4 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = None
    border = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    for key, value in [('val', 'single'), ('sz', '4'), ('space', '1'), ('color', ACCENT)]:
        bottom.set(qn('w:' + key), value)
    border.append(bottom); p._p.get_or_add_pPr().append(border)
    return p


def cell_margins(cell, top=50, bottom=50, left=70, right=70):
    prop = cell._tc.get_or_add_tcPr()
    for old in prop.findall(qn('w:tcMar')): prop.remove(old)
    margins = OxmlElement('w:tcMar')
    for key, value in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement('w:' + key)
        node.set(qn('w:w'), str(value)); node.set(qn('w:type'), 'dxa'); margins.append(node)
    prop.append(margins)


class Renderer:
    def __init__(self, base, width, code_style="mn-gray", language=None, *, locale='es', generic=False):
        self.base, self.width = Path(base), width
        self.figures = self.tables = self.listings = 0
        self.code_style, self.language = code_style, language
        self.generic = generic
        self.labels = ('Figure', 'Table', 'Listing', 'Code', 'Diagram') if locale == 'en' else (
            'Figura', 'Tabla', 'Listado', 'Código', 'Diagrama')

    def picture(self, paragraph, path, width):
        shape = paragraph.add_run().add_picture(str(path), width=Cm(width))
        if getattr(self, 'image_border', False):
            line = OxmlElement('a:ln')
            line.set('w', '6350')  # Half a point, independent of image dimensions.
            fill = OxmlElement('a:solidFill')
            color = OxmlElement('a:srgbClr'); color.set('val', '808080')
            fill.append(color); line.append(fill)
            dash = OxmlElement('a:prstDash'); dash.set('val', 'solid'); line.append(dash)
            shape._inline.graphic.graphicData.pic.spPr.append(line)
        return shape

    def path(self, value):
        p = Path(value)
        return p if p.is_absolute() else self.base / p

    def figure(self, container, path, caption, width=12.4):
        path = self.path(path)
        if not path.is_file():
            raise FileNotFoundError(path)
        self.figures += 1
        p = text(container, center=True, keep=True)
        p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(1)
        from PIL import Image
        with Image.open(path) as im:
            # Bound height as well as width so tall terminal captures fit a page.
            bounded = min(float(width), self.width, 19 * im.width / im.height)
        self.picture(p, path, bounded)
        cap = text(container, center=True)
        cap.paragraph_format.space_before = Pt(0); cap.paragraph_format.space_after = Pt(6); cap.paragraph_format.line_spacing = 1
        prefix = cap.add_run(f'{self.labels[0]} {self.figures}. '); prefix.bold = True
        suffix = cap.add_run(caption); suffix.italic = True; suffix.font.color.rgb = RGBColor.from_string('555555')
        for run in (prefix, suffix): set_run_font(run); run.font.size = Pt(7.5)

    def table(self, container, block):
        headers, rows = block.get('headers', []), block.get('rows', [])
        if not headers or any(len(row) != len(headers) for row in rows):
            raise ValueError('Tabla con columnas inconsistentes.')
        self.tables += 1
        if block.get('caption'):
            p = text(container, f'{self.labels[1]} {self.tables}. {block["caption"]}', size=8, bold=True, color='555555', keep=True)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
        table = container.add_table(rows=1, cols=len(headers))
        table.autofit = False
        from docx.enum.table import WD_TABLE_ALIGNMENT
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = block.get('widths') or [self.width / len(headers)] * len(headers)
        if len(widths) != len(headers) or any(w <= 0 for w in widths):
            raise ValueError('Anchos de tabla inválidos.')
        factor = self.width / sum(widths)
        for i, label in enumerate(headers):
            cell = table.rows[0].cells[i]; clear(cell); shade(cell, '374151' if self.generic else ACCENT); cell_margins(cell, 35, 35, 50, 50)
            p = text(cell, label, size=block.get('font_size', 7.8), bold=True, color='FFFFFF', center=True)
            p.paragraph_format.space_after = Pt(0)
        header = OxmlElement('w:tblHeader'); table.rows[0]._tr.get_or_add_trPr().append(header)
        for ri, row in enumerate(rows):
            cells = table.add_row().cells
            for i, value in enumerate(row):
                clear(cells[i]); cell_margins(cells[i], 30, 30, 50, 50)
                p = text(cells[i], value, size=block.get('font_size', 7.8), bold=bool(i == 0 and block.get('first_col_bold')))
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1
        for i, width in enumerate(widths):
            table.columns[i].width = Cm(width * factor)
            for cell in table.columns[i].cells: cell.width = Cm(width * factor)
        borders = OxmlElement('w:tblBorders')
        for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            node = OxmlElement('w:' + edge)
            for key, value in [('val', 'single'), ('sz', '4'), ('color', 'BFBFBF')]: node.set(qn('w:' + key), value)
            borders.append(node)
        table._tbl.tblPr.append(borders)
        for row in table.rows: row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        spacer = text(container, '', size=3)
        spacer.paragraph_format.space_after = Pt(0); spacer.paragraph_format.line_spacing = Pt(3)

    def block(self, container, b):
        kind = b.get('tipo')
        if kind == 'texto':
            text(container, b.get('contenido', ''))
        elif kind == 'rich':
            p = text(container, center=b.get('align') == 'center')
            if b.get('indent_cm') is not None: p.paragraph_format.left_indent = Cm(b['indent_cm'])
            if b.get('hanging_cm') is not None: p.paragraph_format.first_line_indent = Cm(-b['hanging_cm'])
            for value, fmt in b.get('partes', []):
                r = p.add_run(value); set_run_font(r); r.font.size = Pt(fmt.get('size') or 9.5)
                r.bold = fmt.get('bold', False); r.italic = fmt.get('italic', False)
                r.font.subscript = fmt.get('subscript', False); r.font.superscript = fmt.get('superscript', False)
                if fmt.get('color'): r.font.color.rgb = RGBColor.from_string(fmt['color'].lstrip('#'))
        elif kind in ('bullet', 'lista'):
            for item in [b.get('texto', '')] if kind == 'bullet' else b.get('items', []):
                p = text(container, '• ' + item); p.paragraph_format.left_indent = Cm(.3)
        elif kind == 'heading':
            if self.generic:
                container.add_heading(b.get('texto', ''), level=b.get('nivel', 2))
            else:
                heading(container, b.get('texto', ''), b.get('nivel', 2))
        elif kind in ('codigo', 'comandos'):
            src = self.path(b['path']).read_text() if b.get('path') else b.get('inline', '') or ''
            if b.get('titulo'):
                if kind == 'comandos':
                    text(container, b['titulo'], size=8, bold=True, keep=True)
                else:
                    self.listings += 1
                    text(container, f'{self.labels[2]} {self.listings}. {b["titulo"]}', size=8, bold=True, keep=True)
            if kind == 'codigo' and self.code_style == 'clean-image':
                from render_code import render_code
                paths = render_code(src, self.base / 'evidencias/codigo', filename=b.get('path'), language=self.language)
                for index, image in enumerate(paths, 1):
                    p = text(container, center=True, keep=False)
                    from PIL import Image
                    with Image.open(image) as im:
                        from render_code import CODE_DPI
                        native_width = im.width / CODE_DPI * 2.54
                        width = min(native_width, self.width, 19 * im.width / im.height)
                    self.picture(p, image, width)
                    if len(paths) > 1: text(container, f'{self.labels[3]} · {index}/{len(paths)}', size=7.5, center=True)
            else:
                p = text(container, size=7.4)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                pf = p.paragraph_format
                pf.space_before = Pt(2); pf.space_after = Pt(5); pf.line_spacing = Pt(9.2)
                pf.left_indent = Cm(.25); pf.right_indent = Cm(.1)
                shade(p, 'F4F4F4')
                if kind == 'comandos':
                    border = OxmlElement('w:pBdr')
                    for edge in ('top', 'left', 'bottom', 'right'):
                        node = OxmlElement('w:' + edge)
                        for key, value in [('val','single'), ('sz','4'), ('space','3'), ('color','D0D0D0')]:
                            node.set(qn('w:' + key), value)
                        border.append(node)
                    p._p.get_or_add_pPr().append(border)
                for i, line in enumerate(src.split('\n')):
                    if i: p.add_run().add_break()
                    run = p.add_run(line or ' '); set_run_font(run); run.font.size = Pt(7.4)
        elif kind == 'figura':
            self.figure(container, b['path'], b.get('caption', ''), b.get('width_cm', 12.4))
        elif kind == 'tabla':
            self.table(container, b)
        elif kind == 'salto_pagina':
            container.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif kind == 'ecuacion':
            from matplotlib.mathtext import math_to_image
            with tempfile.TemporaryDirectory(prefix='labforge-math-') as tmp:
                image = Path(tmp) / 'equation.png'
                math_to_image('$' + b.get('latex', '') + '$', image, dpi=200, format='png')
                from PIL import Image
                with Image.open(image) as im:
                    width = min(self.width, im.width / 200 * 2.54)
                p = text(container, center=True)
                self.picture(p, image, width)
            if b.get('caption'): text(container, b['caption'], size=8, center=True)
        elif kind == 'diagrama':
            with tempfile.TemporaryDirectory(prefix='labforge-diagram-') as tmp:
                source, image = Path(tmp) / 'figure.mmd', Path(tmp) / 'figure.png'
                source.write_text(b['mermaid'])
                subprocess.run(['mmdc', '-i', str(source), '-o', str(image)], check=True, capture_output=True)
                self.figure(container, image, b.get('caption', self.labels[4]))
        else:
            raise ValueError(f'Tipo de bloque no admitido: {kind}')


def build(report, template, output, base_dir):
    doc = Document(template)
    if len(doc.tables) != 4 or len(doc.tables[0].rows) < 7 or len(doc.tables[1].rows) < 5:
        raise ValueError('La plantilla debe conservar las cuatro tablas del formato estudiante. Usa el formato incluido o una copia compatible.')
    section = doc.sections[0]
    width = min(16.2, section.page_width.cm - section.left_margin.cm - section.right_margin.cm - .4)
    import unicodedata
    course = unicodedata.normalize('NFKD', report.get('meta', {}).get('curso', '')).encode('ascii', 'ignore').decode().lower().strip()
    selected = report.get('workflow', {}).get('code_style') or ('mn-gray' if course == 'mn' or 'metodos numericos' in course else 'clean-image')
    if selected not in ('mn-gray', 'clean-image'): raise ValueError('Estilo de código desconocido: ' + selected)
    render = Renderer(base_dir, width, selected, report.get('workflow', {}).get('language'))
    render.image_border = report.get('workflow', {}).get('image_border', False)
    normal = doc.styles['Normal']; normal.font.name = FONT_NAME; normal.font.size = Pt(9.5)
    # Preserve the chosen template header while filling its body tables.
    info = doc.tables[0]
    meta, cover = report.get('meta', {}), report.get('portada', {})
    for row, col, value in [(1, 1, meta.get('curso', '')), (2, 1, meta.get('titulo', '')),
        (3, 1, meta.get('lab_numero', '')), (3, 3, meta.get('periodo', '')), (3, 5, meta.get('ciclo', '')),
        (4, 1, meta.get('fecha', '')), (4, 3, meta.get('hora_entrega', '')),
        (5, 0, '\n'.join(cover.get('integrantes', []))), (6, 0, cover.get('docente', ''))]:
        cell = info.cell(row, col); clear(cell); text(cell, value, size=9)
    for row in info.rows:
        seen = set()
        for cell in row.cells:
            if cell._tc in seen: continue
            seen.add(cell._tc)
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for r in p.runs:
                    set_run_font(r); r.font.size = Pt(8.5)
    shade(info.cell(0, 0), ACCENT)
    for r in info.cell(0, 0).paragraphs[0].runs: r.font.color.rgb = RGBColor(255, 255, 255)
    results = doc.tables[1]
    results._tbl.remove(results.rows[0]._tr)
    # Long content must flow across pages; inherited exact heights/cantSplit hide text.
    for table in doc.tables[1:]:
        for row in table.rows:
            prop = row._tr.get_or_add_trPr()
            for tag in ('w:trHeight', 'w:cantSplit'):
                for node in prop.findall(qn(tag)): prop.remove(node)
    sections = report.get('secciones', [])
    for row in results.rows: clear(row.cells[0]); cell_margins(row.cells[0])
    bar = text(results.cell(0, 0), 'SOLUCIÓN Y RESULTADOS', size=11.5, bold=True, color='FFFFFF', center=True, keep=True)
    shade(bar, ACCENT)
    bar.paragraph_format.space_before = Pt(2); bar.paragraph_format.space_after = Pt(4)
    # Stable semantic IDs; legacy reports may use Roman numerals, resolved by position.
    slots = {'resueltos': 0, 'propuestos': 1, 'cuestionario': 2, 'conclusiones': 3}
    for i, item in enumerate(sections):
        slot = slots.get(item.get('id'), min(i, 3))
        c = results.cell(slot, 0)
        heading(c, item.get('titulo', ''), 1)
        for block in item.get('bloques', []): render.block(c, block)
    for row in results.rows:
        if not row.cells[0].paragraphs: row.cells[0].add_paragraph()
    if report.get('respuestas'):
        c = results.cell(2, 0)
        for i, response in enumerate(report['respuestas'], 1): text(c, f'Respuesta {i}. {response}')
    retro = doc.tables[2].cell(1, 0); clear(retro)
    for paragraph in report.get('retroalimentacion', '').split('\n'):
        text(retro, paragraph)
    refs = doc.tables[3].cell(1, 0); clear(refs)
    for i, ref in enumerate(report.get('referencias', []), 1):
        p = text(refs, f'[{i}] {ref}', size=8.4)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Cm(.75); p.paragraph_format.first_line_indent = Cm(-.75)
    if not refs.paragraphs: refs.add_paragraph()
    appendix = report.get('anexo')
    if appendix:
        heading(doc, appendix.get('titulo', 'ANEXO'), 1)
        if appendix.get('estructura'):
            render.table(doc, {'headers': ['Ruta', 'Contenido'], 'rows': appendix['estructura']})
        if appendix.get('comandos'):
            render.block(doc, {'tipo': 'codigo', 'inline': appendix['comandos'], 'titulo': 'Reproducción'})
    doc.core_properties.title = meta.get('titulo', '')
    doc.core_properties.author = ', '.join(cover.get('integrantes', []))
    apply_document_fonts(doc)
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)


def build_generic(report, template, output, base_dir):
    doc = Document(template) if template else Document()
    page = doc.sections[-1]
    width = page.page_width.cm - page.left_margin.cm - page.right_margin.cm - .4
    meta, cover, workflow = (report.get(key, {}) for key in ('meta', 'portada', 'workflow'))
    locale = meta.get('idioma', 'es')
    en = locale == 'en'
    code_style = workflow.get('code_style', 'mn-gray')
    if code_style not in ('mn-gray', 'clean-image'):
        raise ValueError('Estilo de código desconocido / Unknown code style: ' + code_style)
    render = Renderer(base_dir, width, code_style, workflow.get('language'), locale=locale, generic=True)
    render.image_border = workflow.get('image_border', False)
    title = meta.get('titulo', '')
    authors = ', '.join(cover.get('integrantes', []))
    doc.add_heading(title, level=0)
    for value in (meta.get('curso'), meta.get('fecha'), authors, cover.get('docente')):
        if value:
            doc.add_paragraph(value)
    for section in report.get('secciones', []):
        doc.add_heading(section.get('titulo', ''), level=1)
        for block in section.get('bloques', []):
            render.block(doc, block)
    if report.get('respuestas'):
        doc.add_heading('Answers' if en else 'Respuestas', level=1)
        for i, answer in enumerate(report['respuestas'], 1):
            doc.add_paragraph(f'{i}. {answer}')
    if report.get('retroalimentacion'):
        doc.add_heading('Feedback' if en else 'Retroalimentación', level=1)
        doc.add_paragraph(report['retroalimentacion'])
    if report.get('referencias'):
        doc.add_heading('References' if en else 'Referencias', level=1)
        for i, reference in enumerate(report['referencias'], 1):
            doc.add_paragraph(f'[{i}] {reference}')
    if appendix := report.get('anexo'):
        doc.add_heading(appendix.get('titulo', 'Appendix' if en else 'Anexo'), level=1)
        if appendix.get('estructura'):
            render.table(doc, {'headers': ['Path', 'Contents'] if en else ['Ruta', 'Contenido'],
                               'rows': appendix['estructura']})
        if appendix.get('comandos'):
            render.block(doc, {'tipo': 'codigo', 'inline': appendix['comandos'],
                               'titulo': 'Reproduction' if en else 'Reproducción'})
    doc.core_properties.title = title
    doc.core_properties.author = authors
    doc.core_properties.language = locale
    doc.save(output)
