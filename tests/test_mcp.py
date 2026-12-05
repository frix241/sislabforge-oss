"""Exercise the real MCP process and client, including access boundaries."""
from contextlib import asynccontextmanager
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from package_labkit import package


@unittest.skipUnless(find_spec('mcp'), 'Install scripts/requirements-mcp.txt to test MCP')
class McpTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.cwd = Path(temp).resolve()
        self.workspace = self.cwd / 'workspace with spaces'
        self.workspace.mkdir()
        self.guide = self.workspace / 'guía.md'
        self.guide.write_text('Guía\nResuelve el ejercicio.\n', encoding='utf-8')

    @asynccontextmanager
    async def session(self, installation=ROOT):
        import anyio
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        params = StdioServerParameters(
            command=sys.executable, cwd=str(self.cwd),
            args=[str(installation / 'scripts/labforge_mcp.py'), '--workspace', str(self.workspace)],
        )
        with anyio.fail_after(15):
            async with stdio_client(params) as (reader, writer), ClientSession(reader, writer) as client:
                self.assertEqual((await client.initialize()).serverInfo.name, 'SisLabForge')
                yield client

    async def call(self, client, tool, **arguments):
        result = await client.call_tool(tool, arguments)
        self.assertFalse(result.isError, result.content)
        return result.structuredContent

    async def fails(self, client, tool, message, **arguments):
        result = await client.call_tool(tool, arguments)
        self.assertTrue(result.isError, result)
        self.assertIn(message, result.content[0].text)

    async def test_workflow_from_another_directory(self):
        from docx import Document

        docx = self.workspace / 'guía.docx'
        document = Document()
        document.add_paragraph('Guía en DOCX')
        document.save(docx)
        (self.workspace / 'texto.txt').write_text('Guía en texto', encoding='utf-8')
        (self.workspace / 'inválida.txt').write_bytes(b'\xff')
        async with self.session() as client:
            self.assertEqual({tool.name for tool in (await client.list_tools()).tools}, {
                'list_labs', 'inspect_lab', 'read_guide', 'init_lab', 'validate_lab', 'inventory',
                'analyze_tables',
            })
            for name, text in [('guía.docx', 'Guía en DOCX'), ('texto.txt', 'Guía en texto')]:
                self.assertEqual((await self.call(client, 'read_guide', path=name))['text'], text)
            first = await self.call(client, 'read_guide', path=self.guide.name, limit=5)
            second = await self.call(client, 'read_guide', path=self.guide.name, offset=first['next_offset'])
            self.assertEqual(first['text'], 'Guía\n')
            self.assertEqual(first['text'] + second['text'], self.guide.read_text(encoding='utf-8'))
            self.assertIsNone(second['next_offset'])
            self.assertEqual((await self.call(client, 'read_guide', path=self.guide.name, offset=100))['text'], '')
            await self.fails(client, 'read_guide', 'greater than or equal', path=self.guide.name, offset=-1)
            await self.fails(client, 'read_guide', 'less than or equal', path=self.guide.name, limit=12001)

            await self.fails(client, 'init_lab', 'decode', directory='SO/Fallo', guide='inválida.txt')
            self.assertFalse((self.workspace / 'SO').exists())
            created = await self.call(client, 'init_lab', directory='SO/Lab08', guide=self.guide.name,
                                      title='Práctica 08', language='python')
            self.assertEqual(created, {'lab': 'SO/Lab08/lab.json5'})
            config = self.workspace / created['lab']
            original = config.read_bytes()
            await self.fails(client, 'init_lab', 'Ya existe', directory='SO/Lab08', title='No sobrescribir')
            self.assertEqual(config.read_bytes(), original)
            self.assertEqual((config.parent / 'documentos/guia.txt').read_text(encoding='utf-8'),
                             self.guide.read_text(encoding='utf-8'))
            self.assertEqual(await self.call(client, 'list_labs'), {'labs': []})
            self.assertEqual(await self.call(client, 'list_labs', directory='SO'), {'labs': ['SO/Lab08']})
            self.assertEqual(await self.call(client, 'list_labs', directory='SO/Lab08'), {'labs': ['SO/Lab08']})
            report = await self.call(client, 'inspect_lab', directory='SO/Lab08')
            self.assertEqual(report['meta']['titulo'], 'Práctica 08')
            self.assertIn('cuestionario', [section['id'] for section in report['sections']])
            self.assertEqual(report['coverage'], [])
            self.assertEqual(report['guide'], 'documentos/guía.md')
            draft = await self.call(client, 'validate_lab', directory='SO/Lab08')
            final = await self.call(client, 'validate_lab', directory='SO/Lab08', mode='final')
            self.assertEqual(draft['errors'], [])
            self.assertIn('Información básica pendiente: curso', draft['warnings'])
            self.assertIn('Información básica pendiente: curso', final['errors'])
            self.assertIn('Falta la matriz de cobertura de la guía.', final['errors'])
            inventory = await self.call(client, 'inventory')
            self.assertIn(('estudiante', 'student_template'),
                          {(asset['id'], asset['kind']) for asset in inventory['assets']})
            self.assertIn(('capture', 'capture_profile'),
                          {(asset['id'], asset['kind']) for asset in inventory['assets']})

    async def test_access_boundary_applies_to_nested_reads(self):
        outside = self.cwd / 'outside'
        outside.mkdir()
        outside_guide = outside / 'secret.txt'
        outside_guide.write_text('Not a lab guide')
        (outside / 'lab.json5').write_text('Outside, not JSON')
        (self.workspace / 'external').symlink_to(outside, target_is_directory=True)
        (self.workspace / 'internal.txt').symlink_to(self.guide)
        (self.workspace / 'dangling').symlink_to(self.workspace / 'uncreated', target_is_directory=True)
        async with self.session() as client:
            # In-scope aliases are accepted, but aliases for an init destination are never replaced.
            self.assertEqual((await self.call(client, 'read_guide', path='internal.txt'))['text'],
                             self.guide.read_text(encoding='utf-8'))
            for path, message in [(str(outside_guide), 'ruta relativa'),
                                  ('../outside/secret.txt', 'fuera del workspace'),
                                  ('external/secret.txt', 'fuera del workspace')]:
                await self.fails(client, 'read_guide', message, path=path)
            await self.fails(client, 'list_labs', 'fuera del workspace', directory='external')
            await self.fails(client, 'init_lab', 'fuera del workspace', directory='external/practice')
            await self.fails(client, 'init_lab', 'Ya existe', directory='dangling')
            self.assertFalse((self.workspace / 'uncreated').exists())
            self.assertFalse((outside / 'practice').exists())
            await self.call(client, 'init_lab', directory='Lab')
            lab = self.workspace / 'Lab'
            config = lab / 'lab.json5'
            report = json.loads(config.read_text())
            config.unlink()
            config.symlink_to(outside / 'lab.json5')
            self.assertEqual(await self.call(client, 'list_labs'), {'labs': []})
            await self.fails(client, 'inspect_lab', 'fuera del workspace', directory='Lab')
            await self.fails(client, 'validate_lab', 'fuera del workspace', directory='Lab')
            config.unlink()

            workflow = report['workflow']
            workflow['guide'] = '../external/secret.txt'
            workflow['coverage'] = [{'status': 'done', 'artifacts': [str(outside / 'artifact.png')]}]
            report['secciones'][0]['bloques'] = [{'tipo': 'codigo', 'path': '../../outside/secret.py'}]
            workflow['tasks'] = [
                {'id': key, 'command': 'never executed', 'sources': ['src/in.py']}
                for key in ('linked', 'hashed', 'pending')
            ]
            config.write_text(json.dumps(report))
            (lab / 'evidencias/linked.json').symlink_to(outside / 'lab.json5')
            (lab / 'evidencias/hashed.json').write_text(json.dumps({
                'command': 'never executed', 'exit_code': 0,
                'hashes': {str(outside_guide): hashlib.sha256(outside_guide.read_bytes()).hexdigest()},
            }))
            final = await self.call(client, 'validate_lab', directory='Lab', mode='final')
            blocked = [error for error in final['errors'] if 'fuera del workspace' in error]
            self.assertEqual(len(blocked), 5, final)
            for path in ['../../outside/secret.py', 'artifact.png', '../external/secret.txt',
                         'evidencias/linked.json', str(outside_guide)]:
                self.assertTrue(any(path in error for error in blocked), final)
            self.assertIn('Sin ejecución registrada: pending', final['errors'])
            self.assertEqual(await self.call(client, 'list_labs'), {'labs': ['Lab']})

    async def test_packaged_server_reads_guide_and_assets(self):
        kit = package(self.cwd / 'portable kit')
        (self.workspace / 'samples.csv').write_text('Unit,Value\ncm,5\n')
        async with self.session(kit) as client:
            guide = await self.call(client, 'read_guide', path=self.guide.name)
            self.assertEqual(guide['text'], self.guide.read_text(encoding='utf-8'))
            self.assertEqual((await self.call(client, 'analyze_tables', path='samples.csv'))['rows'], [['cm', '5']])
            inventory = await self.call(client, 'inventory')
            self.assertTrue(any(asset['id'] == 'estudiante' and Path(asset['path']).is_relative_to(kit)
                                for asset in inventory['assets']))
        self.assertTrue((kit / 'scripts/requirements-mcp.txt').is_file())
        self.assertTrue((kit / 'docs/mcp.md').is_file())
        self.assertTrue((kit / 'docs/mcp.en.md').is_file())

    async def test_custom_bilingual_reports_from_template_and_blank(self):
        from docx import Document

        template = Document()
        template.sections[0].header.paragraphs[0].text = 'Research station'
        template.add_paragraph('Template notes')
        template.save(self.workspace / 'letterhead.docx')
        sections = [{'id': f'part-{i}', 'title': f'Section {i}'} for i in range(1, 7)]
        async with self.session() as client:
            await self.fails(client, 'init_lab', 'unique IDs', directory='Invalid', profile='generic',
                             sections=[sections[0], sections[0]])
            self.assertFalse((self.workspace / 'Invalid').exists())
            await self.fails(client, 'init_lab', 'fuera del workspace', directory='External',
                             profile='generic', template='../letterhead.docx')
            await self.call(client, 'init_lab', directory='Chem/Lab', profile='generic', locale='en',
                            sections=sections, template='letterhead.docx')
            report = await self.call(client, 'inspect_lab', directory='Chem/Lab')
            self.assertEqual(report['report_profile'], 'generic')
            self.assertEqual(report['meta']['titulo'], 'New lab')
            self.assertEqual([section['id'] for section in report['sections']], [s['id'] for s in sections])
            await self.call(client, 'init_lab', directory='Fisica', profile='generic')
            for directory, locale in [('Chem/Lab', 'en'), ('Fisica', 'es')]:
                config = self.workspace / directory / 'lab.json5'
                source = json.loads(config.read_text())
                source['meta'].update(curso='Science', fecha='2026-01-15')
                source['portada']['integrantes'] = ['Ada']
                source['referencias'] = ['Lab notebook']
                for section in source['secciones']:
                    section['bloques'] = [{'tipo': 'tabla', 'headers': ['Unit', 'Value'], 'rows': [['cm', '5']]}]
                config.write_text(json.dumps(source))
                final = await self.call(client, 'validate_lab', directory=directory, mode='final')
                self.assertEqual(final['errors'], [])
                result = subprocess.run([sys.executable, str(ROOT / 'scripts/labforge.py'),
                                         'render', str(config), '--format', 'docx'],
                                        cwd=self.cwd, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                doc = Document(config.parent / 'entrega/lab.docx')
                headings = [p.text for p in doc.paragraphs if p.style.name == 'Heading 1']
                if locale == 'en':
                    self.assertEqual(headings, [s['title'] for s in sections] + ['References'])
                    self.assertEqual(doc.sections[0].header.paragraphs[0].text, 'Research station')
                    self.assertEqual(doc.paragraphs[0].text, 'Template notes')
                else:
                    self.assertIn('Metodología', headings)
                    self.assertEqual(headings[-1], 'Referencias')
                    self.assertEqual(doc.paragraphs[0].text, 'Nueva práctica')
                self.assertEqual(doc.tables[-1].cell(1, 1).text, '5')

    async def test_table_analysis_preserves_data_and_reports_shape(self):
        from docx import Document
        from openpyxl import Workbook

        (self.workspace / 'data.csv').write_text('Label;Value\n"row; one";5\nrow two;6\n')
        (self.workspace / 'data.tsv').write_text('cm\t5\nkm\t6\n')
        self.guide.write_text('```\n| fake |\n| --- |\n```\n\n'
                              '| Unit | Value |\n| --- | --- |\n| g |\n| x \\| y | 7 |\n')
        workbook = Workbook()
        workbook.active.title = 'Raw'
        workbook.active.append(('Unit', 'Value'))
        workbook.active.append(('cm', 5))
        results = workbook.create_sheet('Results')
        results.append(('Observation', 'Derived'))
        results.append(('missing', '=1+2'))
        workbook.save(self.workspace / 'measurements.xlsx')
        document = Document()
        table = document.add_table(rows=2, cols=2)
        table.cell(0, 0).merge(table.cell(0, 1)).text = 'Temperature'
        table.cell(1, 0).text = '20'
        table.cell(1, 1).text = 'C'
        document.save(self.workspace / 'form.docx')
        self.write_ruled_pdf(self.workspace / 'form.pdf')
        (self.cwd / 'outside.csv').write_text('private\n')
        (self.workspace / 'alias.csv').symlink_to(self.cwd / 'outside.csv')

        async with self.session() as client:
            csv = await self.call(client, 'analyze_tables', path='data.csv', limit=1)
            self.assertEqual((csv['headers'], csv['rows'], csv['row_count'], csv['column_count']),
                             (['Label', 'Value'], [['row; one', '5']], 2, 2))
            self.assertEqual(csv['next_row_offset'], 1)
            tail = await self.call(client, 'analyze_tables', path='data.csv', row_offset=csv['next_row_offset'])
            self.assertEqual(tail['rows'], [['row two', '6']])
            self.assertIsNone(tail['next_row_offset'])
            tsv = await self.call(client, 'analyze_tables', path='data.tsv', first_row_header=False)
            self.assertIsNone(tsv['headers'])
            self.assertEqual(tsv['rows'], [['cm', '5'], ['km', '6']])
            md = await self.call(client, 'analyze_tables', path=self.guide.name, first_row_header=False)
            self.assertEqual((md['headers'], md['rows'], md['uneven_row_count']),
                             (['Unit', 'Value'], [['g'], ['x | y', '7']], 1))
            xlsx = await self.call(client, 'analyze_tables', path='measurements.xlsx', index=1)
            self.assertEqual((xlsx['sheet'], xlsx['rows']), ('Results', [['missing', '']]))
            missing = await self.call(client, 'analyze_tables', path='measurements.xlsx', index=2)
            self.assertFalse(missing['found'])
            docx = await self.call(client, 'analyze_tables', path='form.docx')
            self.assertEqual((docx['headers'], docx['rows']), (['Temperature', ''], [['20', 'C']]))
            pdf = await self.call(client, 'analyze_tables', path='form.pdf')
            self.assertEqual((pdf['page'], pdf['headers'], pdf['rows']), (1, ['Unit', 'Value'], [['cm', '5']]))
            await self.fails(client, 'analyze_tables', 'fuera del workspace', path='alias.csv')
            await self.fails(client, 'analyze_tables', 'less than or equal', path='data.csv', limit=101)

    @staticmethod
    def write_ruled_pdf(path):
        content = b'10 10 m 110 10 l 10 40 m 110 40 l 10 70 m 110 70 l 10 10 m 10 70 l 60 10 m 60 70 l 110 10 m 110 70 l S\n'
        content += b'BT /F1 10 Tf 1 0 0 1 20 52 Tm (Unit) Tj 1 0 0 1 70 52 Tm (Value) Tj 1 0 0 1 20 22 Tm (cm) Tj 1 0 0 1 70 22 Tm (5) Tj ET\n'
        objects = [
            b'<< /Type /Catalog /Pages 2 0 R >>',
            b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 120 80] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
            b'<< /Length %d >>\nstream\n' % len(content) + content + b'endstream',
        ]
        pdf = bytearray(b'%PDF-1.4\n')
        offsets = []
        for index, obj in enumerate(objects, 1):
            offsets.append(len(pdf))
            pdf += b'%d 0 obj\n' % index + obj + b'\nendobj\n'
        xref = len(pdf)
        pdf += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1)
        for offset in offsets:
            pdf += b'%010d 00000 n \n' % offset
        pdf += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, xref)
        path.write_bytes(pdf)

    def test_startup_rejects_missing_workspace(self):
        for args in [[], ['--workspace', str(self.cwd / 'missing')], ['--workspace', str(self.guide)]]:
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, str(ROOT / 'scripts/labforge_mcp.py'), *args],
                                        cwd=self.cwd, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(result.stdout, '')
                self.assertIn('error:', result.stderr)
