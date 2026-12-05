"""Observable workflow tests; graphical capture is a separate environment check."""
import contextlib
import copy
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import labforge
from student_report import build
from docx import Document


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='labforge-test-')
        self.base = Path(self.temp.name)
        self.path = self.base / 'lab.json5'
        report = labforge.load(labforge.ROOT / 'examples/python/lab.json5')
        self.report = copy.deepcopy(report)
        self.report['workflow']['code_style']='mn-gray'
        (self.base / 'src').mkdir()
        shutil.copy(labforge.ROOT / 'examples/python/src/interpolacion.py', self.base / 'src/interpolacion.py')
        shutil.copy(labforge.ROOT / 'examples/python/guia.md', self.base / 'guia.md')
        self.report['workflow']['tasks'][0]['capture'] = False
        labforge.save(self.path, self.report)

    def tearDown(self):
        self.temp.cleanup()

    def test_run_and_detect_stale_source_and_missing_output(self):
        labforge.run_task(self.path, 'e01')
        result = json.loads((self.base / 'evidencias/datos/resultado.json').read_text())
        self.assertEqual(result['value'], 3)
        manifest = json.loads((self.base / 'evidencias/e01.json').read_text())
        self.assertEqual(manifest['exit_code'], 0)
        self.assertEqual(manifest['shell'], 'fish')
        errors, _ = labforge.validate(self.report, self.base)
        self.assertFalse(errors)
        with (self.base / 'src/interpolacion.py').open('a') as f:
            f.write('\nprint("changed")\n')
        errors, _ = labforge.validate(self.report, self.base)
        self.assertTrue(any('modificada' in e for e in errors))
        (self.base / 'evidencias/datos/resultado.json').unlink()
        errors, _ = labforge.validate(self.report, self.base)
        self.assertTrue(any('resultado.json' in e for e in errors))

    def test_failure_is_recorded_and_not_success(self):
        self.report['workflow']['tasks'][0]['command'] = 'python3 -c "import sys; sys.exit(7)"'
        self.report['workflow']['tasks'][0]['outputs'] = []
        labforge.save(self.path, self.report)
        with self.assertRaises(RuntimeError): labforge.run_task(self.path, 'e01')
        self.assertEqual(json.loads((self.base / 'evidencias/e01.json').read_text())['exit_code'], 7)

    def test_template_preserves_tables_and_all_sections(self):
        for i in range(8):
            self.report['secciones'].append({'id': f'extra-{i}', 'titulo': f'Adicional {i}', 'bloques': [{'tipo':'texto','contenido':f'Contenido adicional {i}'}]})
        self.report['secciones'][0]['bloques'].append({'tipo':'tabla','headers':['A','B'],'rows':[['1','2']]})
        self.report['retroalimentacion'] = 'Comentario de demostración'
        output = self.base / 'report.docx'
        build(self.report, labforge.ROOT / 'assets/templates/estudiante.docx', output, self.base)
        doc = Document(output)
        self.assertEqual(len(doc.tables), 4)
        self.assertEqual(len(doc.sections[0].header.tables), 1)
        self.assertEqual(doc.sections[0].header.tables[0].cell(0, 1).text, 'SisLabForge')
        extracted = labforge.extract(output)
        self.assertIn('formato estudiante', extracted)
        self.assertIn('Contenido adicional 7', extracted)
        self.assertIn('Comentario de demostración', extracted)
        self.assertNotIn('formato docente', extracted)
        # Parent content rows must flow across pages.
        from docx.oxml.ns import qn
        for row in doc.tables[1].rows:
            prop = row._tr.get_or_add_trPr()
            self.assertIsNone(prop.find(qn('w:cantSplit')))
            self.assertIsNone(prop.find(qn('w:trHeight')))

    def test_final_requires_coverage_and_execution(self):
        self.report['workflow']['coverage'] = []
        errors, _ = labforge.validate(self.report, self.base, final=True)
        self.assertTrue(any('cobertura' in e for e in errors))
        self.assertTrue(any('ejecución' in e for e in errors))

    def test_missing_image_is_an_error(self):
        self.report['secciones'][0]['bloques'].append({'tipo':'figura','path':'missing.png'})
        errors, _ = labforge.validate(self.report, self.base)
        self.assertTrue(any('missing.png' in e for e in errors))

    def test_long_output_uses_real_terminal_pages(self):
        calls = []
        def fake_window(command, output, cwd, timeout):
            calls.append(command)
            output = Path(output); output.write_bytes(b'test-double')
            log = output.with_suffix('.log')
            log.write_text('\n'.join(f'line {i}' for i in range(45)) if len(calls) == 1 else 'page')
            return 0, log
        with patch.object(labforge, '_capture_window', side_effect=fake_window):
            rc, log = labforge.capture('python src/ex.py', self.base / 'cap.png', self.base)
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 4)
        self.assertTrue(all(c.startswith('cat ') for c in calls[1:]))
        self.assertEqual(len(log.read_text().splitlines()), 45)
        self.assertEqual(len(list(self.base.glob('cap-page*.png'))), 3)

    def test_lab07_profile_keeps_code_math_and_captions(self):
        from docx.oxml.ns import qn
        from PIL import Image
        Image.new('RGB', (300, 200), 'white').save(self.base / 'figure.png')
        self.report['secciones'][0]['bloques'] = [
            {'tipo':'heading','texto':'Ejercicio 1','nivel':2},
            {'tipo':'codigo','inline':'x = 1;\ny = 2;','titulo':''},
            {'tipo':'rich','align':'center','partes':[['x', {'superscript': True}], ['2', {'font':'Arial'}]]},
            {'tipo':'figura','path':'figure.png','caption':'Gráfica de prueba.'}]
        path = self.base / 'style.docx'
        build(self.report, labforge.ROOT / 'assets/templates/estudiante.docx', path, self.base)
        doc = Document(path)
        self.assertEqual(len(doc.tables[1].rows), 4)
        paras = doc.tables[1].cell(0,0).paragraphs
        code = next(p for p in paras if 'x = 1;' in p.text)
        self.assertEqual(code.text, 'x = 1;\ny = 2;')
        self.assertTrue(all(r.font.name == 'Times New Roman' for r in code.runs))
        self.assertIsNone(code._p.pPr.find(qn('w:pBdr')))
        caption = next(p for p in paras if p.text.startswith('Figura 1.'))
        self.assertTrue(any(r.bold and 'Figura 1.' in r.text for r in caption.runs))
        self.assertEqual(len(doc.tables[0].rows), 7)
        cover_text = ' '.join(cell.text for row in doc.tables[0].rows for cell in row.cells)
        self.assertNotIn('CUI:', cover_text)
        self.assertNotIn('GRUPO DE LABORATORIO:', cover_text)
        self.assertNotIn('Listado', labforge.extract(path))

    def test_default_capture_keeps_real_fish_starship_and_legibility(self):
        import os
        import subprocess
        options = labforge.capture_options()
        self.assertIn('window.opacity=1.0', options)
        self.assertIn('font.size=13.0', options)
        self.assertFalse(any('shell' in opt or 'starship' in opt or 'user' in opt for opt in options))
        script = self.base / 'real-prompt.fish'
        marker, log = self.base / 'prompt.exit', self.base / 'prompt.log'
        script.write_text(labforge.capture_runner('printf "real-output\\n"', self.base, log, marker))
        subprocess.run(['fish', '--no-execute', str(script)], check=True)
        env = os.environ.copy(); env['TERM'] = 'xterm-256color'
        process = subprocess.run(['fish', '--login', '--interactive', '-c', 'source ' + labforge.fish_quote(script)],
                                 env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(marker.read_text(), '0')
        self.assertEqual(log.read_text(), 'real-output\n')
        self.assertNotIn('estudiante@lab07', process.stdout)

    def test_asset_inventory_lists_only_existing_resources(self):
        inventory = labforge.asset_inventory(self.path)
        self.assertEqual(inventory['defaults']['capture_terminal'], 'alacritty')
        self.assertTrue(inventory['assets'])
        for asset in inventory['assets']:
            self.assertTrue(Path(asset['path']).is_file())
            if asset['kind'] == 'tui_design_preview': self.assertFalse(asset['report_evidence'])
        self.assertIn('custom_typography', inventory['capabilities'])

    def test_selected_capture_profile_is_used_and_changes_invalidate_evidence(self):
        profile=self.base/'capture.toml'
        profile.write_text('[window]\nopacity = 1.0\n[font]\nsize = 13.0\n')
        self.report['workflow']['capture_profile']='capture.toml'
        self.report['workflow']['tasks'][0].update(capture=True, outputs=[])
        labforge.save(self.path,self.report)
        def fake_capture(command, output, cwd, timeout, profile=None):
            self.assertEqual(Path(profile),self.base/'capture.toml')
            output=Path(output);output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(b'capture-test-double')
            log=output.with_suffix('.log');log.write_text('test double only')
            return 0,log
        with patch.object(labforge,'capture',side_effect=fake_capture):labforge.run_task(self.path,'e01')
        errors,_=labforge.validate(self.report,self.base)
        self.assertFalse(errors)
        profile.write_text('[window]\nopacity = 1.0\n[font]\nsize = 14.0\n')
        errors,_=labforge.validate(self.report,self.base)
        self.assertTrue(any('capture.toml' in e for e in errors))
        profile.write_text('[terminal]\nshell = "invented"\n')
        with self.assertRaises(ValueError):labforge.capture_options(profile)

    def test_other_courses_render_clean_code_images(self):
        self.report['workflow']['code_style']='clean-image'
        self.report['secciones'][0]['bloques']=[{'tipo':'codigo','inline':'print(42)','titulo':'Ejemplo'}]
        output=self.base/'clean.docx'
        build(self.report,labforge.ROOT/'assets/templates/estudiante.docx',output,self.base)
        self.assertEqual(len(Document(output).inline_shapes),1)
        self.assertTrue(list((self.base/'evidencias/codigo').glob('*.png')))
        self.assertNotIn('print(42)',labforge.extract(output))

    def test_default_and_relative_outputs_stay_in_the_lab_directory(self):
        output=labforge.render(self.path,fmt='docx',draft=True)
        self.assertEqual(output,self.base/'entrega/lab.docx')
        nested=labforge.render(self.path,out='entrega/revision',fmt='docx',draft=True)
        self.assertEqual(nested,self.base/'entrega/revision/lab.docx')

    def test_paths_with_spaces_are_resolved_from_lab(self):
        (self.base / 'src/my source.py').write_text('print(42)')
        self.report['secciones'][0]['bloques'] = [{'tipo':'codigo','path':'src/my source.py','titulo':'Spaces'}]
        build(self.report, labforge.ROOT / 'assets/templates/estudiante.docx', self.base / 'space.docx', self.base)
        self.assertIn('print(42)', labforge.extract(self.base / 'space.docx'))


if __name__ == '__main__':
    unittest.main()
