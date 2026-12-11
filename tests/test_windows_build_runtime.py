"""Unreviewed interpreter versions stop before dependency checks or output writes."""
from contextlib import redirect_stderr
import importlib.util
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class WindowsBuildRuntimeTests(unittest.TestCase):
    def test_unreviewed_python_is_rejected_before_dependency_checks_and_output(self):
        spec = importlib.util.spec_from_file_location('test_windows_builder', Path(__file__).parents[1] / 'scripts/build-windows.py')
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with TemporaryDirectory() as directory:
            output = Path(directory) / 'not-created'
            for version in ((3, 14, 3), (3, 14, 12), (3, 15, 0)):
                with self.subTest(version=version), \
                     patch.object(builder, 'sys', SimpleNamespace(platform='win32', version_info=version)), \
                     patch.object(builder.platform, 'machine', return_value='AMD64'), \
                     patch.object(builder.metadata, 'version') as dependency_check, \
                     redirect_stderr(StringIO()) as error, self.assertRaises(SystemExit) as caught:
                    builder.main(['--output', str(output)])
                self.assertEqual(caught.exception.code, 2)
                self.assertIn('CPython 3.14.11', error.getvalue())
                dependency_check.assert_not_called()
                self.assertFalse(output.exists())
