import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import labforge
from student_report import build
from docx import Document


class CaptureLayoutRegressions(unittest.TestCase):
    def test_last_code_page_is_not_enlarged_to_fill_the_page(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            source='\n'.join(['int example_variable_with_long_name = 123;']*64+['}'])
            report={'meta':{'curso':'Sistemas Operativos'},'workflow':{'code_style':'clean-image','language':'c'},
                    'secciones':[{'id':'resueltos','titulo':'Prueba','bloques':[{'tipo':'codigo','inline':source,'titulo':'Fragmento'}]}]}
            output=root/'document.docx';build(report,labforge.ROOT/'assets/templates/estudiante.docx',output,root)
            shapes=Document(output).inline_shapes
            self.assertEqual(len(shapes),3)
            self.assertLess(shapes[-1].height.cm,3,'La llave final no debe ocupar una página')
            self.assertAlmostEqual(shapes[0].width.cm,shapes[-1].width.cm,places=2)

    def test_cosmic_starts_native_alacritty_instead_of_xvfb(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with patch.dict(os.environ,{'XDG_CURRENT_DESKTOP':'COSMIC','XDG_SESSION_TYPE':'wayland','WAYLAND_DISPLAY':'wayland-test'},clear=False), \
                 patch.object(labforge.shutil,'which',side_effect=lambda name:'/usr/bin/'+name), \
                 patch.object(labforge.subprocess,'Popen',side_effect=RuntimeError('test-stop')) as spawn:
                with self.assertRaises(RuntimeError):labforge._capture_window('printf test',root/'capture.png',root)
            self.assertEqual(spawn.call_args.args[0][0],'alacritty')

    def test_cosmic_portal_preserves_actual_png_bytes(self):
        from PIL import Image
        from types import SimpleNamespace
        import hashlib
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);original=root/'portal.png';destination=root/'evidence.png'
            Image.new('RGB',(8,8),(12,34,56)).save(original)
            with patch.object(labforge.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=str(original)+'\n',stderr='')) as portal:
                labforge.cosmic_screenshot(destination)
            self.assertEqual(hashlib.sha256(original.read_bytes()).digest(),hashlib.sha256(destination.read_bytes()).digest())
            self.assertEqual(portal.call_args.args[0][0],'cosmic-screenshot')

    def test_cosmic_cancel_does_not_create_evidence(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as temp:
            destination=Path(temp)/'evidence.png'
            with patch.object(labforge.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='',stderr='')):
                with self.assertRaisesRegex(RuntimeError,'cancelado'):labforge.cosmic_screenshot(destination)
            self.assertFalse(destination.exists())

    def test_desktop_diagnostic_reports_denied_socket_connection(self):
        with patch.dict(os.environ,{'XDG_RUNTIME_DIR':'/run/user/1000','WAYLAND_DISPLAY':'wayland-test',
                                    'DBUS_SESSION_BUS_ADDRESS':'unix:path=/run/user/1000/bus'},clear=True), \
             patch('socket.socket') as socket:
            socket.return_value.__enter__.return_value.connect.side_effect=PermissionError(1,'Operation not permitted')
            records=labforge.desktop_access()
            self.assertEqual([r['service'] for r in records],['Wayland','D-Bus'])
            self.assertTrue(all(r['errno']==1 and not r['connected'] for r in records))

if __name__=='__main__':unittest.main()
