"""The frozen rehearsal cannot select transport fixtures outside its reviewed set."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class PackagedBrowserSelectionTests(unittest.TestCase):
    def test_unreviewed_or_miscounted_selection_fails_before_package_or_library_access(self):
        script = Path(__file__).resolve().parents[1] / 'scripts/verify-packaged-browser.py'
        with TemporaryDirectory() as directory:
            target = Path(directory) / 'must-not-be-created'
            for pattern, count in [('PLC route', '1'), ('input palette drag', '2')]:
                result = subprocess.run([sys.executable, str(script), '--package', str(Path(directory) / 'absent'),
                    '--work', str(target), '--grep', pattern, '--expected-tests', count], capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 2)
                self.assertIn('Select only reviewed cases', result.stderr)
                self.assertFalse(target.exists())
