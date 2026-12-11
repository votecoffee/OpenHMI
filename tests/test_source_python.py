"""Exact authored Python bytes across offline source/review; no execution."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from openhmi.project_source import export_source, source_diagnostics, read_json, json_bytes
from openhmi.source_python import extract_python, MAX_PYTHON, INVENTORY
from openhmi.source_transfer import prepare_source_request
from tests import test_project_source as fixtures

ROOT = Path(__file__).resolve().parents[1]
HANDLERS = b'# coding: cp1252\r\n# Caf\xe9 unchanged\r\nraise RuntimeError("NEVER EXECUTE")\r\n'
WORKERS = '# UTF-8 剂量\nimport nonexistent_source_fixture_dependency\nraise RuntimeError("NEVER EXECUTE")\n'.encode()


class SourcePythonTests(unittest.TestCase):
    fixture = fixtures.ProjectSourceTests.fixture

    def authored(self, root):
        database, state, _ = self.fixture(root)
        action, worker = root / 'authored.py', root / 'worker.py'
        action.write_bytes(HANDLERS); worker.write_bytes(WORKERS)
        return database, state, action, worker

    def cli(self, *args):
        # Both export/read and extract must remain offline, with no user imports.
        code = """import sys
from unittest.mock import patch
from openhmi.source_cli import main
with patch('openhmi.server.create_app', side_effect=AssertionError('No runtime')), patch('socket.socket', side_effect=AssertionError('No network')), patch('openhmi.application.Application.load_handlers', side_effect=AssertionError('No handler load')):
    raise SystemExit(main(sys.argv[1:]))
"""
        return subprocess.run([sys.executable, '-c', code, *map(str, args)], cwd=ROOT,
                              capture_output=True, timeout=30)

    def test_real_cli_export_validate_prepare_and_review_preserve_authored_bytes(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        database, state, action, worker = self.authored(root)
        before = database.read_bytes()
        source = root / 'source'
        result = self.cli('export', database, source, '--handlers', action, '--worker-handlers', worker)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(database.read_bytes(), before)
        self.assertEqual((source / 'python/handlers.py').read_bytes(), HANDLERS)
        self.assertEqual((source / 'python/worker-handlers.py').read_bytes(), WORKERS)
        self.assertEqual(action.read_bytes(), HANDLERS)
        self.assertEqual(worker.read_bytes(), WORKERS)
        inventory = read_json((source / INVENTORY).read_bytes())
        self.assertEqual(inventory['project_id'], state['project_id'])
        self.assertEqual(set(inventory['files']), {'handlers', 'worker-handlers'})
        self.assertEqual(self.cli('validate', source).returncode, 0)
        # Plain authored edits need no hash updates and do not rewrite Python.
        changed = HANDLERS + b'# manual edit\r\n'
        (source / 'python/handlers.py').write_bytes(changed)
        request = root / 'request.json'
        prepared = self.cli('prepare', source, '--project-instance', 'a' * 32,
                            '--reason', 'Offline fixture', '--output', request)
        self.assertEqual(prepared.returncode, 0, prepared.stderr.decode())
        self.assertNotIn('NEVER EXECUTE', request.read_text(encoding='utf-8'))
        self.assertNotIn('python_files', json.loads(request.read_bytes()))
        review = root / 'review'
        extracted = self.cli('extract-python', source, review)
        self.assertEqual(extracted.returncode, 0, extracted.stderr.decode())
        self.assertEqual((review / 'handlers.py').read_bytes(), changed)
        self.assertEqual((review / 'worker-handlers.py').read_bytes(), WORKERS)
        receipt = read_json((review / 'review.openhmi.json').read_bytes())
        self.assertEqual(receipt['files']['handlers']['sha256'], hashlib.sha256(changed).hexdigest())
        self.assertEqual(receipt['files']['worker-handlers']['size'], len(WORKERS))
        self.assertEqual(receipt['project_id'], state['project_id'])
        refused = self.cli('extract-python', source, review)
        self.assertEqual(refused.returncode, 1)
        self.assertEqual((review / 'handlers.py').read_bytes(), changed)
        self.assertEqual((source / 'python/handlers.py').read_bytes(), changed)

    def test_invalid_inventory_syntax_budget_and_unmanaged_python(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        database, state, action, _ = self.authored(root)
        source = root / 'source'
        export_source(database, source, handlers=action)
        manifest = source / INVENTORY
        original = manifest.read_bytes()
        cases = [dict(project_id='f' * 32), dict(version=2),
                 dict(files={'handlers': '../authored.py'}), dict(files={'unknown': 'python/handlers.py'}),
                 dict(files={})]
        for changes in cases:
            data = read_json(original); data.update(changes)
            manifest.write_bytes(json_bytes(data))
            report = source_diagnostics(source)
            self.assertFalse(report['valid'])
            self.assertEqual(report['diagnostics'][0]['file'], INVENTORY)
            with self.assertRaises(ValueError):
                prepare_source_request(source, 'a' * 32, 'Invalid Python inventory')
            self.assertFalse((root / 'review').exists())
        manifest.write_bytes(original)
        module = source / 'python/handlers.py'
        for raw in (b'def broken(:\n', b'return 1\n', b'#' * (MAX_PYTHON + 1)):
            module.write_bytes(raw)
            report = source_diagnostics(source)
            self.assertFalse(report['valid'])
            self.assertEqual(report['diagnostics'][0]['code'], 'source.python')
            self.assertEqual(report['diagnostics'][0]['file'], 'python/handlers.py')
            with self.assertRaises(ValueError): extract_python(source, root / 'review')
        self.assertFalse((root / 'review').exists())
        module.unlink()
        missing = source_diagnostics(source)
        self.assertEqual(missing['diagnostics'][0]['file'], 'python/handlers.py')
        self.assertFalse(missing['valid'])
        plain = root / 'plain'
        export_source(database, plain)
        (plain / 'unmanaged.py').write_bytes(b'not Python syntax')
        self.assertTrue(source_diagnostics(plain)['valid'])
        with self.assertRaisesRegex(ValueError, 'no declared Python'):
            extract_python(plain, root / 'empty')
        self.assertFalse((root / 'empty').exists())

    def test_reparse_boundary_and_failed_export_do_not_create_output(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        database, _, action, _ = self.authored(root)
        action.write_bytes(b'def invalid(:\n')
        with self.assertRaises(ValueError):
            export_source(database, root / 'bad', handlers=action)
        self.assertFalse((root / 'bad').exists())
        # Mock only the filesystem reparse observation: real byte transfer is
        # covered above, while Windows symlink creation needs host privileges.
        action.write_bytes(HANDLERS)
        original = Path.lstat
        def reparse(part):
            actual = original(part)
            return SimpleNamespace(st_mode=actual.st_mode, st_file_attributes=0x400) if part == action else actual
        with patch.object(Path, 'lstat', autospec=True, side_effect=reparse):
            with self.assertRaisesRegex(ValueError, 'reparse'):
                export_source(database, root / 'linked', handlers=action)
        self.assertFalse((root / 'linked').exists())
