import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import labforge
import workspace_wizard as wizard
from package_labkit import package


class WorkspaceTests(unittest.TestCase):
    def test_interactive_start_asks_lab_and_uses_dropped_documents(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            from docx import Document
            doc=Document();doc.add_paragraph('Ejercicio 1: interpolar dos puntos.');doc.save(folder/'guia.docx')
            import shutil
            shutil.copy2(labforge.ROOT/'assets/templates/estudiante.docx',folder/'formato.docx')
            found=wizard.discover(folder)
            self.assertEqual([p.name for p in found['guides']],['guia.docx'])
            self.assertEqual([p.name for p in found['templates']],['formato.docx'])
            answers=['MN Lab07','','Métodos Numéricos','','octave','2','','','']
            with patch('builtins.input',side_effect=answers) as ask, contextlib.redirect_stdout(io.StringIO()):
                path=wizard.main(folder)
            self.assertIn('Qué laboratorio',ask.call_args_list[0].args[0])
            report=labforge.load(path)
            self.assertEqual(report['workflow']['code_style'],'mn-gray')
            self.assertTrue((path.parent/report['workflow']['guide']).is_file())
            self.assertTrue((path.parent/report['workflow']['template']).is_file())
            self.assertTrue((path.parent/'PROMPT_PARA_LLM.md').is_file())
            self.assertTrue((folder/'guia.docx').is_file())
            with self.assertRaises(ValueError):wizard.prepare(folder,'MN Lab07',folder/'guia.docx','MN','octave')

    def test_routes_to_existing_course_and_keeps_previous_work(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);kit=root/'LabForge';kit.mkdir()
            labforge.save(kit/'workspace.json',{'labs_root':'..'})
            lab=root/'SO/Lab08';lab.mkdir(parents=True);(lab/'previo.txt').write_text('Conservar')
            guide=root/'guia.md';guide.write_text('Semáforos')
            with contextlib.redirect_stdout(io.StringIO()):path=wizard.prepare(kit,'SO Lab08',guide,'Sistemas Operativos','C')
            self.assertEqual(path,lab/'lab.json5')
            self.assertEqual((lab/'previo.txt').read_text(),'Conservar')
            self.assertTrue((lab/'src').is_dir())
            self.assertEqual(labforge.load(path)['workflow']['output_dir'],'entrega')
            with self.assertRaises(ValueError):wizard.project_destination(kit,'Lab08','SO',course_folder='../escape')

    def test_course_not_language_selects_code_style(self):
        self.assertEqual(wizard.default_code_style('Métodos Numéricos'),'mn-gray')
        self.assertEqual(wizard.default_code_style('MN'),'mn-gray')
        self.assertEqual(wizard.default_code_style('Sistemas Operativos'),'clean-image')

    def test_portable_package_preserves_user_inputs_and_has_no_missing_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'kit';root.mkdir();(root/'guia.pdf').write_bytes(b'user document')
            package(root)
            self.assertEqual((root/'guia.pdf').read_bytes(),b'user document')
            for rel in ['iniciar.py','scripts/workspace_wizard.py','scripts/render_code.py','assets/templates/estudiante.docx','skills/informes-laboratorio-generico/SKILL.md']:
                self.assertTrue((root/rel).is_file(),rel)
            self.assertIn('Qué laboratorio',(root/'scripts/sislabforge_runtime/workspace_wizard.py').read_text())

if __name__=='__main__':unittest.main()
