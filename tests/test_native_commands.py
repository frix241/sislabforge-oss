import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import labforge
from student_report import build
from docx import Document
from docx.oxml.ns import qn


class NativeCommandsTests(unittest.TestCase):
    def test_two_captures_are_signed_and_resume_uses_execution_steps_file(self):
        import capture_session
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'programa.c').write_text('int main(void) { return 0; }')
            profile = root/'profile.toml';profile.write_text('[font]\nsize=14\n')
            task = {'id':'e01', 'command':'printf compilado; and printf resultado',
                    'sources':['programa.c'], 'outputs':[], 'capture_compilation':True,
                    'capture_pages':False, 'steps':[{'command':'printf compilado'}, {'command':'printf resultado'}]}
            config = root/'lab.json5'
            labforge.save(config, {'workflow':{'tasks':[task], 'capture_profile':str(profile)}})
            def capture(command, output, cwd, timeout, **kwargs):
                self.assertTrue(kwargs['capture_compilation'])
                self.assertFalse(kwargs['paginate'])
                output.parent.mkdir(parents=True, exist_ok=True)
                for path in [output, output.with_name(output.stem+'-compilacion.png')]:
                    Image.new('RGB',(16,16),'white').save(path)
                labforge.save(output.with_suffix('.steps.json'), {'exit_code':0, 'steps':[
                    {'command':step['command'], 'exit_code':0, 'duration_seconds':0.01} for step in task['steps']]})
                log=root/'temporary.log';log.write_text('compilado\nresultado\n')
                return 0,log
            with patch.object(capture_session,'check_desktop',return_value='cosmic'), \
                 patch.object(labforge,'capture',side_effect=capture) as captured, \
                 contextlib.redirect_stdout(io.StringIO()):
                first=capture_session.run_session(config)
                second=capture_session.run_session(config)
            self.assertEqual(captured.call_count,1)
            self.assertEqual(first['state'],'complete')
            self.assertEqual(second['tasks']['e01'],'reused')
            record=labforge.load(root/'evidencias/e01.json')
            self.assertEqual(len(record['captures']),2)
            self.assertIn('evidencias/capturas/e01.steps.json',record['hashes'])

    def test_native_program_receives_terminal_ctrl_c_and_records_it(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'programa.c').write_text('#include <stdio.h>\n#include <unistd.h>\n'
                'int main(void) { puts("ESPERANDO"); for (;;) pause(); }\n')
            task = {'id': 'e01', 'command': 'gcc programa.c -pthread -o programa; and ./programa',
                    'cwd': '.', 'capture': False, 'sources': ['programa.c'], 'outputs': ['programa'],
                    'steps': [{'command': 'gcc programa.c -pthread -o programa'},
                              {'command': './programa', 'interrupt_after': .2, 'expected_exit_codes': [130]}]}
            config = root / 'lab.json5'
            labforge.save(config, {'workflow': {'tasks': [task]}})
            with contextlib.redirect_stdout(io.StringIO()):
                labforge.run_task(config, 'e01')
            record = labforge.load(root / 'evidencias/e01.json')
            observed = record['observed_steps'][1]
            self.assertEqual(observed['command'], './programa')
            self.assertEqual(observed['exit_code'], 130)
            self.assertTrue(observed['interrupt_sent'])
            self.assertEqual(observed['interruption'], 'ctrl-c')
            self.assertFalse(observed['escalated'])
            log = (root / record['log']).read_text()
            self.assertIn('ESPERANDO', log)
            self.assertIn('^C', log)  # The terminal driver echoes the actual VINTR byte.
            for unwanted in ['timeout ', 'stdbuf ', 'tail -', 'terminal_step.py']:
                self.assertNotIn(unwanted, log)

    def test_compilation_barrier_prevents_execution_until_capture_coordinator_releases_it(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            marker, log, status = root / 'exit', root / 'log', root / 'steps'
            steps = [{'command': 'printf compilado'}, {'command': 'touch ejecutado'}]
            script = root / 'session.fish'
            script.write_text(labforge.capture_runner('native', root, log, marker, steps=steps,
                                                      status_path=status, capture_compilation=True))
            with (root / 'console').open('w') as console:
                process = subprocess.Popen(['fish', '--no-config', '-c', 'source '+labforge.fish_quote(script)],
                                           stdout=console, stderr=subprocess.STDOUT)
                try:
                    deadline = time.monotonic() + 3
                    while not Path(str(status)+'.compiled').exists() and time.monotonic() < deadline:
                        time.sleep(.02)
                    self.assertTrue(Path(str(status)+'.compiled').exists())
                    self.assertFalse((root / 'ejecutado').exists())
                    Path(str(status)+'.continue').write_text('1')
                    process.wait(timeout=3)
                    self.assertEqual(marker.read_text(), '0')
                    self.assertTrue((root / 'ejecutado').exists())
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait()

    def test_command_frames_match_mn_even_when_source_uses_images(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = {'workflow': {'code_style': 'clean-image'},
                      'secciones': [{'id': 'resueltos', 'titulo': 'Ejercicio', 'bloques': [
                          {'tipo': 'comandos', 'inline': 'gcc programa.c -pthread -o programa\n./programa'}]}]}
            path = root / 'report.docx'
            build(report, labforge.ROOT / 'assets/templates/estudiante.docx', path, root)
            doc = Document(path)
            paragraphs = list(doc.element.body.iter(qn('w:p')))
            matching = [p for p in paragraphs if 'gcc programa.c' in ''.join(p.itertext())]
            self.assertTrue(matching)
            p = matching[0]
            self.assertEqual(p.find('.//'+qn('w:shd')).get(qn('w:fill')), 'F4F4F4')
            border = p.find('.//'+qn('w:pBdr'))
            for edge in ['top', 'left', 'bottom', 'right']:
                side = border.find(qn('w:'+edge))
                self.assertEqual(side.get(qn('w:color')), 'D0D0D0')
                self.assertEqual(side.get(qn('w:sz')), '4')
            command_run = next(r for r in p.findall(qn('w:r'))
                               if 'gcc programa.c' in ''.join(t.text or '' for t in r.iter(qn('w:t'))))
            self.assertEqual(command_run.find('.//'+qn('w:rFonts')).get(qn('w:ascii')), 'Times New Roman')

    def test_disabling_log_pages_does_not_open_cat_sessions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); log = root / 'log'; log.write_text('salida\n'*100)
            with patch.object(labforge, '_capture_window', return_value=(0, log)) as window:
                labforge.capture('./programa', root/'e01.png', root, paginate=False)
            self.assertEqual(window.call_count, 1)
            self.assertEqual(window.call_args.args[0], './programa')

    def test_interruption_interval_must_be_finite_positive_number(self):
        for delay in [0, -1, float('nan'), float('inf'), True]:
            with self.subTest(delay=delay), self.assertRaises(ValueError):
                labforge.normalize_steps('./programa', [{'command': './programa', 'interrupt_after': delay}])


if __name__ == '__main__':
    unittest.main()
