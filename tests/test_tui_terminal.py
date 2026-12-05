"""Regression tests through the real TUI terminal and the laboratory files it saves."""
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import labforge


class TerminalSession:
    def __init__(self, directory, *args, width=100, height=30):
        self.fd, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', height, width, 0, 0))

        def attach_terminal():
            os.setsid()
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)

        env = {**os.environ, 'TERM': 'xterm-256color'}
        self.process = subprocess.Popen(
            [str(ROOT / 'target/debug/sislabforge'), *args], cwd=directory,
            stdin=slave, stdout=slave, stderr=slave, env=env, preexec_fn=attach_terminal)
        os.close(slave)
        self.output = b''
        self.wait_for(lambda: b'\x1b[?2004h' in self.output)
        self.wait_for(lambda: b'SisLabForge' in self.output)

    def send(self, value):
        os.write(self.fd, value.encode())

    def wait_for(self, predicate, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return
            if select.select([self.fd], [], [], .03)[0]:
                try:
                    self.output += os.read(self.fd, 65536)
                except OSError:
                    break
        if not predicate():
            raise AssertionError('TUI did not reach the expected state: ' + self.output[-1500:].decode(errors='replace'))

    def close(self):
        if self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGTERM)
        self.process.wait(timeout=5)
        os.close(self.fd)


class TuiTerminalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(['cargo', 'build', '--offline', '-p', 'sislabforge-tui'],
                       cwd=ROOT, capture_output=True, text=True, check=True, timeout=120)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sislabforge-tui-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.path = self.base / 'lab.json5'
        self.document = {
            'meta': {'titulo': 'Prueba TUI', 'future_meta': {'value': 42}},
            'workflow': {'image_border': True, 'future_setting': {'keep': 'original'}},
            'secciones': [{'id': 'resueltos', 'titulo': 'Resultados', 'bloques': [
                {'tipo': 'figura', 'path': 'captura.png', 'caption': 'Resultado', 'width_cm': 8.25}]}],
        }
        self.path.write_text(json.dumps(self.document))

    def start(self, *args, **kwargs):
        terminal = TerminalSession(self.base, *args, **kwargs)
        self.addCleanup(terminal.close)
        return terminal

    def test_edit_and_save_preserves_capture_layout_and_unrecognized_fields(self):
        terminal = self.start('--input', str(self.path), '--tui')
        terminal.send('/set curso Sistemas Operativos\r\x13')
        terminal.wait_for(lambda: labforge.load(self.path).get('meta', {}).get('curso') == 'Sistemas Operativos')
        saved = labforge.load(self.path)
        self.assertTrue(saved['workflow'].get('image_border'), 'Saving removed the image borders')
        self.assertEqual(saved['workflow'].get('future_setting'), {'keep': 'original'})
        self.assertEqual(saved['meta'].get('future_meta'), {'value': 42})
        self.assertEqual(saved['secciones'][0]['bloques'][0].get('width_cm'), 8.25)


    def test_home_lists_laboratories_instead_of_archives_and_assets(self):
        for directory, name in (('archive', 'legacy_report'), ('assets', 'template_report')):
            target = self.base / directory
            target.mkdir()
            (target / (name + '.json5')).write_text(json.dumps(self.document))
        terminal = self.start()
        terminal.wait_for(lambda: b'lab.json5' in terminal.output)
        self.assertNotIn(b'legacy_report', terminal.output)
        self.assertNotIn(b'template_report', terminal.output)

    def test_pasting_a_palette_filter_can_activate_the_filtered_action(self):
        terminal = self.start()
        terminal.send('\x10')
        terminal.wait_for(lambda: b'Esc cerrar' in terminal.output)
        terminal.send('\x1b[B' * 3 + '\x1b[200~atajos\x1b[201~\r')
        terminal.wait_for(lambda: b'Ayuda' in terminal.output)


    def test_background_task_keeps_navigation_and_records_execution(self):
        self.document['workflow']['tasks'] = [{
            'id': 'e01', 'command': "printf 'TUI_JOB_OK\\n'", 'capture': False,
            'cwd': '.', 'timeout': 5, 'sources': [], 'outputs': [],
        }]
        self.path.write_text(json.dumps(self.document))
        terminal = self.start('--input', str(self.path), '--tui')
        terminal.send('/run e01\r\t')
        record = self.base / 'evidencias/e01.json'
        terminal.wait_for(record.exists)
        result = json.loads(record.read_text())
        self.assertEqual(result['exit_code'], 0)
        self.assertIn('TUI_JOB_OK', (self.base / result['log']).read_text())
        terminal.send('\x1b[200~/help\x1b[201~\r')
        terminal.wait_for(lambda: b'Ayuda' in terminal.output)
        terminal.send('\x03')
        self.assertEqual(terminal.process.wait(timeout=5), 0)

    def test_dirty_lab_is_protected_until_saved_and_terminal_restores_on_exit(self):
        terminal = self.start('--input', str(self.path), '--tui', width=44, height=16)
        terminal.send('/set curso Prueba guardada\r\x03')
        terminal.wait_for(lambda: 'Cambios pendientes'.encode() in terminal.output)
        self.assertIsNone(terminal.process.poll())
        terminal.send('\x13')
        terminal.wait_for(lambda: labforge.load(self.path).get('meta', {}).get('curso') == 'Prueba guardada')
        terminal.send('\x03')
        terminal.wait_for(lambda: b'\x1b[?2004l' in terminal.output)
        self.assertEqual(terminal.process.wait(timeout=5), 0)
        self.assertIn(b'\x1b[?1049l', terminal.output)


    def test_ctrl_u_clears_the_active_palette_filter(self):
        terminal = self.start()
        terminal.send('\x10')
        terminal.wait_for(lambda: b'Esc cerrar' in terminal.output)
        terminal.send('\x1b[200~no-match\x1b[201~\x15\x1b[200~atajos\x1b[201~\r')
        terminal.wait_for(lambda: b'Ayuda' in terminal.output)


if __name__ == '__main__':
    unittest.main()
