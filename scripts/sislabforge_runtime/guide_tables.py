"""Extract table cells without inferring values or meanings from a source."""
from contextlib import closing
import csv
from itertools import islice
import re


EXTENSIONS = {'.csv', '.tsv', '.xlsx', '.md', '.markdown', '.docx', '.pdf'}


def _markdown_row(line):
    line = line.strip().removeprefix('|')
    if line.endswith('|') and not line.endswith(r'\|'):
        line = line[:-1]
    return [cell.strip().replace(r'\|', '|') for cell in re.split(r'(?<!\\)\|', line)]


def _markdown(lines):
    fence = None
    header = None
    rows = []
    for line in lines:
        marker = re.match(r'^\s{0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if marker or '|' not in line:
            if rows:
                yield {}, rows
                rows = []
            fence = marker[1] if marker else None
            header = None
            continue
        row = _markdown_row(line)
        if rows:
            rows.append(row)
        elif header and len(header) == len(row) and all(re.fullmatch(r':?-{3,}:?', cell) for cell in row):
            rows = [header]
            header = None
        else:
            header = row
    if rows:
        yield {}, rows


def _word_rows(table):
    seen = set()
    for row in table.rows:
        values = [''] * row.grid_cols_before
        for cell in row.cells:
            values.append('' if cell._tc in seen else cell.text)
            seen.add(cell._tc)
        yield values + [''] * row.grid_cols_after


def _tables(path):
    suffix = path.suffix.lower()
    if suffix in {'.csv', '.tsv'}:
        with path.open(encoding='utf-8-sig', newline='') as file:
            delimiter = '\t' if suffix == '.tsv' else ','
            if suffix == '.csv':
                try:
                    delimiter = csv.Sniffer().sniff(file.read(4096), delimiters=',;').delimiter
                except csv.Error:
                    pass
                file.seek(0)
            yield {}, (row for row in csv.reader(file, delimiter=delimiter, strict=True) if row)
    elif suffix in {'.md', '.markdown'}:
        with path.open(encoding='utf-8') as file:
            yield from _markdown(file)
    elif suffix == '.docx':
        from docx import Document
        for table in Document(path).tables:
            yield {}, _word_rows(table)
    elif suffix == '.xlsx':
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True, keep_links=False)
        try:
            for sheet in book.worksheets:
                yield {'sheet': sheet.title}, sheet.values
        finally:
            book.close()
    elif suffix == '.pdf':
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                for table in page.extract_tables():
                    yield {'page': page.page_number}, table
                page.close()
    else:
        raise ValueError('Formato de tabla no admitido / Unsupported table format.')


def analyze(path, index, row_offset, limit, first_row_header):
    with closing(_tables(path)) as stream:
        selected = next(islice(stream, index, None), None)
        if selected is None:
            return {'index': index, 'found': False}
        location, cells = selected
        # Markdown declares its header in the syntax; other formats rely on the caller.
        has_header = first_row_header or path.suffix.lower() in {'.md', '.markdown'}
        cells = iter(cells)
        header = next(cells, None) if has_header else None
        columns = expected = len(header) if header is not None else 0
        rows = []
        count = uneven = 0
        end = row_offset + limit

        def strings(row):
            return ['' if value is None else str(value) for value in row]

        for count, row in enumerate(cells, 1):
            width = len(row)
            if count == 1 and header is None:
                expected = width
            uneven += width != expected
            columns = max(columns, width)
            if row_offset < count <= end:
                rows.append(strings(row))
        return dict(location, index=index, found=True, headers=strings(header) if header is not None else None,
                    rows=rows, column_count=columns, row_count=count, row_offset=row_offset,
                    uneven_row_count=uneven, next_row_offset=end if end < count else None)
