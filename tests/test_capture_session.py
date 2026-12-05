import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import capture_session
import labforge
from PIL import Image


class CaptureSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / 'src').mkdir()
        (self.root / 'src/program.c').write_text('int main(void) { return 0; }\n')
        self.profile = self.root / 'capture.toml'
        self.profile.write_text('[font]\nsize=14\n')
        self.task = {'id': 'e01', 'command': 'printf resultado', 'sources': ['src/program.c'],
                     'steps': [{'command': 'printf resultado', 'expected_exit_codes': [0]}],
                     'outputs': [], 'capture': True}
        self.report = {'workflow': {'tasks': [self.task], 'capture_profile': str(self.profile)}}
        self.path = self.root / 'lab.json5'
        labforge.save(self.path, self.report)

    def tearDown(self):
        self.temp.cleanup()

    def capture(self, command, output, cwd, timeout, **kwargs):
        # Only the graphical boundary is replaced. Real run_task writes and signs its manifest.
        output.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (16, 16), 'white').save(output)
        log = self.root / 'temporary-log.txt'
        log.write_text('resultado\n')
        labforge.save(output.with_suffix('.steps.json'), {'exit_code': 0, 'steps': [
            {'command': 'printf resultado', 'exit_code': 0, 'duration_seconds': 0.01}]})
        return 0, log

    def run_session(self, **kwargs):
        with patch.object(capture_session, 'check_desktop', return_value='cosmic'), \
             patch.object(labforge, 'capture', side_effect=self.capture) as capture, \
             contextlib.redirect_stdout(io.StringIO()):
            state = capture_session.run_session(self.path, **kwargs)
        return state, capture.call_count

    def test_resume_uses_real_manifest_and_recaptures_changed_source(self):
        state, calls = self.run_session()
        self.assertEqual((state['state'], calls), ('complete', 1))
        self.assertTrue(capture_session.reusable(self.report, self.task, self.root))
        state, calls = self.run_session()
        self.assertEqual((state['tasks']['e01'], calls), ('reused', 0))
        (self.root / 'src/program.c').write_text('int main(void) { return 1; }\n')
        state, calls = self.run_session()
        self.assertEqual((state['tasks']['e01'], calls), ('captured', 1))
        archives = list((self.root / 'evidencias/historico/sesiones').rglob('e01.json'))
        self.assertEqual(len(archives), 1)

    def test_unsigned_and_corrupt_images_and_changed_profile_are_not_reused(self):
        self.run_session()
        manifest = self.root / 'evidencias/e01.json'
        record = labforge.load(manifest)
        record['hashes'] = {}
        labforge.save(manifest, record)
        self.assertFalse(capture_session.reusable(self.report, self.task, self.root))
        self.run_session()
        image = self.root / 'evidencias/capturas/e01.png'
        image.write_bytes(b'not a PNG')
        record = labforge.load(manifest)
        record['hashes']['evidencias/capturas/e01.png'] = labforge.digest(image)
        labforge.save(manifest, record)
        self.assertFalse(capture_session.reusable(self.report, self.task, self.root))
        self.run_session()
        profile2 = self.root / 'other.toml'
        profile2.write_text(self.profile.read_text())
        self.report['workflow']['capture_profile'] = str(profile2)
        self.assertFalse(capture_session.reusable(self.report, self.task, self.root))

    def test_access_denied_changes_no_evidence_and_plan_needs_no_desktop(self):
        with patch.object(capture_session, 'check_desktop', side_effect=RuntimeError('EPERM')), \
             contextlib.redirect_stdout(io.StringIO()):
            plan = capture_session.run_session(self.path, plan=True)
            self.assertEqual(plan['state'], 'plan')
            with self.assertRaisesRegex(RuntimeError, 'EPERM'):
                capture_session.run_session(self.path)
        self.assertFalse((self.root / 'evidencias').exists())

    def test_failed_capture_stops_batch_and_finalizer(self):
        self.report['workflow']['capture_finalize'] = [sys.executable, '-c', 'raise SystemExit(0)']
        labforge.save(self.path, self.report)
        with patch.object(capture_session, 'check_desktop', return_value='cosmic'), \
             patch.object(labforge, 'capture', side_effect=RuntimeError('portal cancelado')), \
             patch.object(capture_session.subprocess, 'run') as finalize, \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, 'portal cancelado'):
                capture_session.run_session(self.path)
        finalize.assert_not_called()
        states = list((self.root / 'evidencias/sesiones').glob('*.json'))
        self.assertEqual(labforge.load(states[0])['state'], 'failed')
        self.assertFalse((self.root / 'evidencias/e01.json').exists())

    def test_finalizer_runs_in_lab_and_failure_can_be_retried_without_recapture(self):
        self.report['workflow']['capture_finalize'] = [sys.executable, '-c',
            'from pathlib import Path; Path("entrega").mkdir(exist_ok=True); '
            'Path("entrega/updated.txt").write_text("updated"); raise SystemExit(7)']
        labforge.save(self.path, self.report)
        with self.assertRaisesRegex(RuntimeError, 'informe falló'):
            self.run_session()
        self.assertTrue((self.root / 'entrega/updated.txt').exists())
        self.report['workflow']['capture_finalize'][-1] = 'print("informe actualizado")'
        labforge.save(self.path, self.report)
        state, calls = self.run_session()
        self.assertEqual((state['state'], calls), ('complete', 0))
        self.assertIn('informe actualizado', (self.root / state['finalize_log']).read_text())

    def test_unknown_task_rejected_before_desktop_or_evidence(self):
        with self.assertRaisesRegex(ValueError, 'desconocidas'):
            capture_session.run_session(self.path, ['p99'], plan=True)
        self.assertFalse((self.root / 'evidencias').exists())


if __name__ == '__main__':
    unittest.main()
