"""CLI-generated requests through actual authorized SQL/HTTP staging."""
import base64
from copy import deepcopy
from io import BytesIO
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from openhmi.project_source import export_source, json_bytes, read_json
from openhmi.project_diff import encoded
from openhmi.projects import ProjectStore
from openhmi.server import create_app
from openhmi.source_transfer import prepare_source_request
from openhmi.security_routes import SecurityChange
from tests.test_security import bootstrap, PASSWORD

ROOT = Path(__file__).resolve().parents[1]


class SourceReconciliationTests(unittest.TestCase):
    def fixture(self, root):
        path = root / 'source.sqlite3'
        app = create_app(path, hold_connections=True)
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory = lambda *_: self.fail('Source staging must not connect')
        client = TestClient(app)
        self.addCleanup(client.close)
        state = client.get('/api/project').json()
        response = client.put('/api/project/draft', json=dict(expected_revision=state['draft_revision'],
            project=dict(title='Source baseline', controls=[dict(kind='numeric', id='value', label='Value', tag='Dose')],
                         tags=[dict(name='Dose', type='number', initial=0.0)])))
        self.assertEqual(response.status_code, 200, response.text)
        # Exercise replacing obsolete restore provenance, not attributing a source
        # stage to an earlier historical revision when it is eventually applied.
        with app.state.store.transaction() as db:
            state = app.state.store._read()
            state['draft_origin'] = dict(source_revision=1, scope='screens', reason='Old restore')
            db.execute('UPDATE project SET state=? WHERE id=1', (encoded(state),))
        source = root / 'files'
        export_source(path, source)
        manifest = source / 'project.openhmi.json'
        data = read_json(manifest.read_bytes())
        data['project']['title'] = 'Reviewed source 剂量'
        buffer = BytesIO()
        Image.new('RGB', (8, 6), '#999999').save(buffer, format='WEBP')
        raw = buffer.getvalue()
        identifier = hashlib.sha256(raw).hexdigest()
        (source / 'assets').mkdir()
        (source / 'assets' / f'{identifier}.webp').write_bytes(raw)
        data['assets'][identifier] = dict(path=f'assets/{identifier}.webp', name='New machine image', media_type='image/webp')
        data['project']['controls'].append(dict(kind='image', id='photo', label='Machine', image=identifier))
        manifest.write_bytes(json_bytes(data))
        instance = app.state.project_instance
        body = prepare_source_request(source, instance, 'Reviewed source change').model_dump()
        return app, client, source, body, identifier, raw

    def counts(self, app):
        with app.state.store._lock:
            return tuple(app.state.store._db.execute('SELECT count(*) FROM ' + name).fetchone()[0]
                         for name in ('canvas_image', 'project_recovery', 'project_revision'))

    def test_cli_preview_stage_keeps_active_and_transport_unchanged_and_retains_audit_recoveries(self):
        folder = self.enterContext(TemporaryDirectory())
        root = Path(folder)
        app, client, source, _, image, raw = self.fixture(root)
        request_file = root / 'request.json'
        result = subprocess.run([sys.executable, '-m', 'openhmi.source_cli', 'prepare', str(source),
            '--project-instance', app.state.project_instance, '--reason', 'Reviewed source change',
            '--output', str(request_file)], cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        body = read_json(request_file.read_bytes())
        request_bytes = request_file.read_bytes()
        repeat = subprocess.run([sys.executable, '-m', 'openhmi.source_cli', 'prepare', str(source),
            '--project-instance', app.state.project_instance, '--reason', 'Reviewed source change',
            '--output', str(request_file)], cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(repeat.returncode, 1)
        self.assertEqual(request_file.read_bytes(), request_bytes)
        source_before = (source / 'project.openhmi.json').read_bytes()
        before, counts = app.state.store.snapshot(), self.counts(app)
        driver_before = deepcopy(app.state.driver.project)
        with patch.object(app.state.driver, 'configure', side_effect=AssertionError('No Apply')):
            preview = client.post('/api/project/source/preview', json=body)
            self.assertEqual(preview.status_code, 200, preview.text)
            self.assertTrue(preview.json()['ready'])
            self.assertEqual(preview.headers['cache-control'], 'private, no-store')
            self.assertEqual(self.counts(app), counts)
            self.assertEqual(app.state.store.snapshot(), before)
            reply = client.post('/api/project/source/stage', json=body)
        self.assertEqual(reply.status_code, 200, reply.text)
        receipt = reply.json()
        after = app.state.store.snapshot()
        self.assertEqual(after['active'], before['active'])
        self.assertEqual(after['active_revision'], before['active_revision'])
        self.assertEqual(after['draft']['title'], 'Reviewed source 剂量')
        self.assertEqual(after['draft_revision'], before['draft_revision'] + 1)
        self.assertIsNone(after['draft_origin']['source_revision'])
        self.assertEqual(after['draft_origin']['reason'], body['reason'])
        self.assertTrue(app.state.driver.plc_hold)
        self.assertEqual(app.state.driver.project, driver_before)
        with app.state.store._lock:
            stored = app.state.store._db.execute('SELECT data,name FROM canvas_image WHERE id=?', (image,)).fetchone()
        self.assertEqual(stored, (raw, 'New machine image'))
        self.assertEqual(self.counts(app), (counts[0] + 1, counts[1] + 2, counts[2]))
        recoveries = receipt['preserved_recoveries']
        self.assertEqual(app.state.store.recovery(recoveries['server'])['local'], before['draft'])
        self.assertEqual(app.state.store.recovery(recoveries['source'])['local'], after['draft'])
        operation = next(item for item in app.state.activity.query()['items'] if item['operation_id'] == reply.headers['x-openhmi-operation-id'])
        self.assertEqual(operation['operation'], 'project_source_stage')
        self.assertEqual(operation['status'], 'succeeded')
        self.assertEqual(reply.headers['x-openhmi-audit-status'], 'succeeded')
        self.assertEqual(operation['outcome']['candidate_hash'], receipt['candidate_hash'])
        self.assertEqual((source / 'project.openhmi.json').read_bytes(), source_before)
        reopened = ProjectStore(root / 'source.sqlite3')
        try:
            self.assertEqual(reopened.snapshot()['draft'], after['draft'])
        finally:
            reopened.close()

    def test_identity_revision_and_base_conflicts_preserve_both_copies(self):
        folder = self.enterContext(TemporaryDirectory())
        app, client, source, body, _, _ = self.fixture(Path(folder))
        before, counts = app.state.store.snapshot(), self.counts(app)
        source_bytes = (source / 'project.openhmi.json').read_bytes()
        cases = []
        for field, value in [('project_instance', 'f' * 32), ('expected_revision', before['draft_revision'] + 1)]:
            bad = deepcopy(body); bad[field] = value; cases.append(bad)
        for field, value in [('project_id', 'f' * 32), ('base_revision', 1), ('base_hash', '0' * 64)]:
            bad = deepcopy(body); bad['source'][field] = value; cases.append(bad)
        for candidate in cases:
            for endpoint in ('preview', 'stage'):
                reply = client.post('/api/project/source/' + endpoint, json=candidate)
                self.assertEqual(reply.status_code, 422 if candidate['source']['base_hash'] == '0' * 64 else 409, reply.text)
                self.assertEqual(app.state.store.snapshot(), before)
                self.assertEqual(self.counts(app), counts)
        current = deepcopy(before['draft']); current['title'] = 'Other editor copy'
        client.put('/api/project/draft', json=dict(project=current, expected_revision=before['draft_revision'])).raise_for_status()
        reply = client.post('/api/project/source/stage', json=body)
        self.assertEqual(reply.status_code, 409)
        self.assertEqual(app.state.store.snapshot()['draft']['title'], 'Other editor copy')
        self.assertEqual((source / 'project.openhmi.json').read_bytes(), source_bytes)

    def test_bad_assets_and_forced_sql_failure_roll_back_draft_assets_and_recoveries(self):
        folder = self.enterContext(TemporaryDirectory())
        app, client, _, body, image, _ = self.fixture(Path(folder))
        before, counts = app.state.store.snapshot(), self.counts(app)
        bad = deepcopy(body); bad['images'][image] = base64.b64encode(b'bad').decode()
        self.assertEqual(client.post('/api/project/source/stage', json=bad).status_code, 422)
        bad = deepcopy(body); bad['source']['assets'][image]['path'] = '../outside.webp'
        self.assertEqual(client.post('/api/project/source/preview', json=bad).status_code, 422)
        with patch.object(app.state.store, '_recover', side_effect=sqlite3.OperationalError('Synthetic recovery write failure')):
            failed = client.post('/api/project/source/stage', json=body)
        self.assertEqual(failed.status_code, 503, failed.text)
        self.assertEqual(failed.headers['cache-control'], 'private, no-store')
        self.assertEqual(failed.headers['x-openhmi-audit-status'], 'uncertain')
        self.assertEqual(app.state.store.snapshot(), before)
        self.assertEqual(self.counts(app), counts)
        self.assertEqual(app.state.activity.query()['items'][0]['status'], 'uncertain')

    def test_live_permissions_and_bindings_override_source_declarations(self):
        folder = self.enterContext(TemporaryDirectory())
        app, client, _, body, _, _ = self.fixture(Path(folder))
        before, counts = app.state.store.snapshot(), self.counts(app)
        bad = deepcopy(body)
        bad['source']['security_groups'].append('Invented')
        bad['source']['project']['controls'][0] = dict(kind='stepper', id='value', label='Value', tag='Dose', security_groups=['Invented'])
        reply = client.post('/api/project/source/stage', json=bad)
        self.assertEqual(reply.status_code, 422, reply.text)
        bootstrap(app)
        self.assertIn(client.post('/api/project/source/stage', json=body).status_code, (401, 403))
        security = app.state.security
        for data in [dict(operation='group', name='Editors', permissions=['project.edit']),
                     dict(operation='user', name='editor', groups=['Editors'], password=PASSWORD)]:
            security.change(SecurityChange(**data, expected_version=security.snapshot()['version'], reason='Synthetic source authorization'), 'fixture')
        client.post('/api/security/login', json=dict(name='editor', password=PASSWORD)).raise_for_status()
        self.assertEqual(client.post('/api/project/source/stage', json=body,
            headers={'Origin': 'https://example.invalid'}).status_code, 403)
        changed = deepcopy(body)
        changed['source']['project']['identity_publication']['username_tag'] = 'ChangedWhileDisabled'
        self.assertEqual(client.post('/api/project/source/stage', json=changed).status_code, 403)
        self.assertEqual(app.state.store.snapshot(), before)
        self.assertEqual(self.counts(app), counts)

    def test_bounded_strict_request_and_no_automatic_replay_after_stage(self):
        folder = self.enterContext(TemporaryDirectory())
        app, client, _, body, _, _ = self.fixture(Path(folder))
        with patch('openhmi.source_routes.MAX_SOURCE_REQUEST', 16):
            self.assertEqual(client.post('/api/project/source/preview', json=body).status_code, 413)
        self.assertEqual(client.post('/api/project/source/preview', content=b'{"x":1,"x":2}').status_code, 422)
        first = client.post('/api/project/source/stage', json=body)
        self.assertEqual(first.status_code, 200, first.text)
        before, counts = app.state.store.snapshot(), self.counts(app)
        second = client.post('/api/project/source/stage', json=body)
        self.assertEqual(second.status_code, 409)
        self.assertEqual(app.state.store.snapshot(), before)
        self.assertEqual(self.counts(app), counts)

    def test_even_an_unchanged_source_stage_consumes_its_revision(self):
        folder = self.enterContext(TemporaryDirectory())
        app, client, _, body, _, _ = self.fixture(Path(folder))
        state = app.state.store.snapshot()
        body['source']['project'] = state['draft']
        body['source']['assets'] = {}
        body['images'] = {}
        preview = client.post('/api/project/source/preview', json=body)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertEqual(preview.json()['changes'], [])
        staged = client.post('/api/project/source/stage', json=body)
        self.assertEqual(staged.status_code, 200, staged.text)
        self.assertEqual(staged.json()['draft_revision'], state['draft_revision'] + 1)
        self.assertEqual(client.post('/api/project/source/stage', json=body).status_code, 409)
