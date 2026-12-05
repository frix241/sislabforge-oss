"""Exercise public entrypoints after packaging, independent of the working directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import labforge
from package_labkit import package


class DistributionLayoutTests(unittest.TestCase):
    def test_public_imports_share_implementation_state(self):
        import student_report
        import capture_session
        from sislabforge_runtime import labforge as engine
        from sislabforge_runtime import student_report as renderer
        from sislabforge_runtime import capture_session as sessions
        self.assertIs(labforge, engine)
        self.assertIs(student_report, renderer)
        self.assertIs(capture_session, sessions)
        self.assertEqual(labforge.ROOT, Path(__file__).resolve().parents[1])

    def test_packaged_cli_runs_from_another_working_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            kit = package(root / 'portable kit')
            inventory = root / 'inventory.json'
            result = subprocess.run(
                [sys.executable, str(kit / 'scripts/labforge.py'), 'inventory', '--out', str(inventory)],
                cwd=root, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(json.loads(inventory.read_text()))
            result = subprocess.run(
                [sys.executable, str(kit / 'scripts/capture_session.py'), '--help'],
                cwd=root, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('--plan', result.stdout)
            self.assertTrue((kit / 'scripts/sislabforge_runtime/student_report.py').is_file())
            self.assertEqual((kit / 'LICENSE').read_bytes(), (labforge.ROOT / 'LICENSE').read_bytes())


if __name__ == '__main__':
    unittest.main()
