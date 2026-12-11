"""Actual SQLite -> deterministic files -> offline shared-rule validation."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from openhmi.canvas import CanvasImages
from openhmi.project_models import Project, SaveRequest
from openhmi.projects import ProjectStore
from openhmi.project_source import export_source, read_source, source_diagnostics, json_bytes, read_json, MAX_SOURCE

ROOT = Path(__file__).resolve().parents[1]


class ProjectSourceTests(unittest.TestCase):
    def fixture(self, root):
        database = root / 'source.sqlite3'
        store = ProjectStore(database)
        images = CanvasImages(store)
        buffer = BytesIO()
        Image.new('RGB', (12, 10), '#999999').save(buffer, format='PNG')
        image = images.put(buffer.getvalue(), 'Machine photo')
        with store.transaction() as db:
            db.execute('CREATE TABLE security_group(name TEXT PRIMARY KEY, permissions TEXT)')
            db.execute('INSERT INTO security_group VALUES(?,?)', ('Operators', 'PRIVATE_PERMISSION_SENTINEL'))
            db.execute('CREATE TABLE private_users(name TEXT, password TEXT)')
            db.execute('INSERT INTO private_users VALUES(?,?)', ('PRIVATE_USER_SENTINEL', 'PRIVATE_PASSWORD_SENTINEL'))
        project = Project.model_validate(dict(title='剂量 source',
            connections=[dict(id='line', name='Line', path='192.0.2.1', enabled=True)],
            tags=[dict(name='Dose', type='number', connection='line', address='_Demo_REAL', writable=True, initial=0.0)],
            controls=[dict(kind='stepper', id='dose', label='剂量', tag='Dose', step=0.25, decimals=2, security_groups=['Operators']),
                      dict(kind='led_display', id='readout', label='Readout', tag='Dose', digits=8, decimals=0),
                      dict(kind='image', id='picture', label='Machine', image=image),
                      dict(kind='button', id='custom', label='Custom', action='reviewed_action')]))
        store.save(SaveRequest(project=project, expected_revision=store.snapshot()['draft_revision']))
        state = store.snapshot()
        store.close()
        return database, state, image

    def test_deterministic_export_roundtrips_configuration_ids_assets_and_no_private_tables(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            database, state, image = self.fixture(root)
            before = database.read_bytes()
            first = export_source(database, root / 'first')
            second = export_source(database, root / 'second')
            self.assertEqual(first.model_dump(), second.model_dump())
            for file in (root / 'first').rglob('*'):
                if file.is_file():
                    self.assertEqual(file.read_bytes(), (root / 'second' / file.relative_to(root / 'first')).read_bytes())
            manifest = (root / 'first' / 'project.openhmi.json').read_bytes()
            self.assertNotIn('secret_references', read_json(manifest))
            self.assertTrue(manifest.endswith(b'\n'))
            self.assertNotIn(b'\r\n', manifest)
            self.assertNotIn(b'PRIVATE_', manifest)
            self.assertEqual(first.project.model_dump(), state['draft'])
            self.assertEqual(first.project_id, state['project_id'])
            self.assertEqual(first.security_groups, ['Operators'])
            self.assertEqual(first.actions, ['reviewed_action'])
            self.assertEqual(first.assets[image].path, f'assets/{image}.webp')
            self.assertEqual(first.assets[image].name, 'Machine photo')
            self.assertEqual(read_source(root / 'first').model_dump(), first.model_dump())
            self.assertEqual(database.read_bytes(), before)

    def test_invalid_edits_assets_and_context_produce_diagnostics_without_touching_source(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            database, _, image = self.fixture(root)
            export_source(database, root / 'files')
            manifest = root / 'files' / 'project.openhmi.json'
            original = manifest.read_bytes()
            cases = [dict(version=4), dict(actions=[]), dict(security_groups=[]),
                     dict(security_groups=['Operators', 'Operators']), dict(actions=[''])]
            for changes in cases:
                value = read_json(original)
                value.update(changes)
                manifest.write_bytes(json_bytes(value))
                before = manifest.read_bytes()
                report = source_diagnostics(root / 'files')
                self.assertFalse(report['valid'])
                self.assertTrue(report['diagnostics'][0]['code'].startswith('source.'))
                self.assertEqual(manifest.read_bytes(), before)
            value = read_json(original)
            value['project']['controls'][0]['tag'] = 'Missing'
            manifest.write_bytes(json_bytes(value))
            self.assertEqual(source_diagnostics(root / 'files')['diagnostics'][0]['code'], 'source.binding')
            value = read_json(original)
            value['assets'][image]['path'] = '../source.sqlite3'
            manifest.write_bytes(json_bytes(value))
            self.assertFalse(source_diagnostics(root / 'files')['valid'])
            manifest.write_bytes(original)
            (root / 'files' / f'assets/{image}.webp').write_bytes(b'corrupted')
            self.assertFalse(source_diagnostics(root / 'files')['valid'])

    def test_json_policy_and_exclusive_export_preserve_existing_python(self):
        self.assertEqual(read_json(b'{"label":"<<<<<<< HEAD","other":"======="}')['label'], '<<<<<<< HEAD')
        self.assertEqual(read_json(b'{"integer":9007199254740993}')['integer'], 9007199254740993)
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e999}', b'\xef\xbb\xbf{}', b' ' * (MAX_SOURCE + 1)):
            with self.assertRaises(ValueError):
                read_json(raw)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            database, _, _ = self.fixture(root)
            output = root / 'files'
            export_source(database, output)
            python = output / 'handlers.py'
            authored = b'# preserve CRLF and exact bytes\r\nraise RuntimeError("DO NOT EXECUTE")\r\n'
            python.write_bytes(authored)
            self.assertTrue(source_diagnostics(output)['valid'])
            with self.assertRaisesRegex(ValueError, 'already exist'):
                export_source(database, output)
            self.assertEqual(python.read_bytes(), authored)

    def test_cli_export_validate_exit_codes_and_no_runtime_startup(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            database, _, _ = self.fixture(root)
            code = """import sys
from unittest.mock import patch
from openhmi.source_cli import main
with patch('openhmi.server.create_app', side_effect=AssertionError('No runtime')), patch('socket.socket', side_effect=AssertionError('No network')):
    raise SystemExit(main(sys.argv[1:]))
"""
            for args in (['export', str(database), str(root / 'source')], ['validate', str(root / 'source')]):
                result = subprocess.run([sys.executable, '-c', code, *args], cwd=ROOT, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                self.assertTrue(json.loads(result.stdout)['valid'])
            missing = subprocess.run([sys.executable, '-m', 'openhmi.source_cli', 'validate', str(root / 'missing')], cwd=ROOT, capture_output=True, timeout=30)
            self.assertEqual(missing.returncode, 1)
            self.assertFalse(json.loads(missing.stdout)['valid'])
