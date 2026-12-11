"""Destination-only source references through real CLI, SQLite and protected HTTP."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from openhmi.project_source import export_source, read_source, json_bytes
from openhmi.source_transfer import prepare_source_request
from tests import test_source_reconciliation as fixtures
from tests.test_frontend_contract import frontend

ROOT = Path(__file__).resolve().parents[1]
SECRET = 'PRIVATE_INITIAL_剂量_7a9'
ROTATED = 'PRIVATE_ROTATED_19e'


class SourceSecretTests(unittest.TestCase):
    fixture = fixtures.SourceReconciliationTests.fixture

    def setup_source(self, root):
        app, client, _, _, _, _ = self.fixture(root)
        state = app.state.store.snapshot()
        project = deepcopy(state['draft'])
        project['tags'].append(dict(name='CameraToken', type='string', initial=SECRET))
        reply = client.put('/api/project/draft', json=dict(expected_revision=state['draft_revision'], project=project))
        self.assertEqual(reply.status_code, 200, reply.text)
        files = root / 'redacted'
        result = subprocess.run([sys.executable, '-m', 'openhmi.source_cli', 'export',
            str((root / 'source.sqlite3')), str(files), '--secret-tag', 'CameraToken'],
            cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertNotIn(SECRET, result.stdout.decode())
        return app, client, files

    def test_cli_redaction_preview_strict_stage_and_private_recovery(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        app, client, files = self.setup_source(root)
        manifest = files / 'project.openhmi.json'
        source = read_source(files)
        self.assertEqual(source.version, 3)
        self.assertEqual(source.secret_references, {'CameraToken': 'destination-tag-initial'})
        self.assertEqual(source.project.tags[-1].initial, '')
        self.assertEqual(source.base_project.tags[-1].initial, '')
        self.assertNotIn(SECRET.encode(), manifest.read_bytes())
        second = root / 'again'
        export_source((root / 'source.sqlite3'), second, secret_tags=['CameraToken'])
        self.assertEqual(manifest.read_bytes(), (second / manifest.name).read_bytes())
        source.project.title = 'Secret-free reviewed edit'
        from openhmi.project_models import TextDisplayControl
        source.project.controls.append(TextDisplayControl(kind='text', id='secret_readout', label='Secret', tag='CameraToken'))
        manifest.write_bytes(json_bytes(source.model_dump()))
        body = prepare_source_request(files, app.state.project_instance, 'Reviewed references').model_dump()
        prepared = root / 'request.json'
        result = subprocess.run([sys.executable, '-m', 'openhmi.source_cli', 'prepare', str(files),
            '--project-instance', app.state.project_instance, '--reason', 'Reviewed references',
            '--output', str(prepared)], cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertNotIn(SECRET.encode(), prepared.read_bytes())
        self.assertEqual(json.loads(prepared.read_bytes()), body)
        before = app.state.store.snapshot()
        with patch.object(app.state.driver, 'configure', side_effect=AssertionError('No Apply')):
            preview = client.post('/api/project/source/preview', json=body)
            self.assertEqual(preview.status_code, 200, preview.text)
            self.assertTrue(preview.json()['ready'])
            self.assertNotIn(SECRET, preview.text)
            rendered = frontend('source_preview', request=body, replies=[preview.json()],
                context={**before, 'project_instance': app.state.project_instance}, texts=[],
                project=preview.json()['candidate_project'], catalog=client.get('/api/catalog').json(),
                live={'project': before['draft'], 'values': {'CameraToken': SECRET, 'Dose': 1.5}, 'connected': True})
            self.assertEqual(rendered['checks'], [True])
            self.assertNotIn(SECRET, rendered['html'])
            self.assertEqual(app.state.store.snapshot(), before)
            stage = client.post('/api/project/source/stage', json=body)
        self.assertEqual(stage.status_code, 200, stage.text)
        self.assertNotIn(SECRET, stage.text)
        self.assertEqual(stage.json()['candidate_hash'], preview.json()['candidate_hash'])
        after = app.state.store.snapshot()
        self.assertEqual(after['draft']['tags'][-1]['initial'], SECRET)
        self.assertEqual(after['draft']['title'], 'Secret-free reviewed edit')
        self.assertEqual(after['active'], before['active'])
        self.assertEqual(after['active_revision'], before['active_revision'])
        self.assertTrue(app.state.driver.plc_hold)
        self.assertEqual(after['draft_revision'], before['draft_revision'] + 1)
        self.assertEqual(client.post('/api/project/source/stage', json=body).status_code, 409)
        self.assertNotIn(SECRET.encode(), manifest.read_bytes())
        # Recovery remains destination-owned, and may contain destination values.
        with app.state.store._lock:
            rows = app.state.store._db.execute('SELECT base_json,local_json FROM project_recovery').fetchall()
        self.assertTrue(any(SECRET in str(row) for row in rows))
        operation = next(item for item in app.state.activity.query()['items']
                         if item['operation_id'] == stage.headers['x-openhmi-operation-id'])
        self.assertEqual(operation['context']['source_version'], 3)
        self.assertEqual(operation['context']['secret_references'], source.secret_references)
        self.assertNotIn(SECRET, str(operation))

    def test_merge_keeps_rotated_destination_value_and_conflict_payload_redacted(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        app, client, files = self.setup_source(root)
        source = read_source(files)
        source.project.title = 'Local edit'
        (files / 'project.openhmi.json').write_bytes(json_bytes(source.model_dump()))
        state = app.state.store.snapshot()
        project = deepcopy(state['draft'])
        project['tags'][-1]['initial'] = ROTATED
        project['title'] = 'Server edit'
        client.put('/api/project/draft', json=dict(expected_revision=state['draft_revision'], project=project)).raise_for_status()
        body = prepare_source_request(files, app.state.project_instance, 'Merge references',
            app.state.store.snapshot()['draft_revision'], reconciliation='merge').model_dump()
        unresolved = client.post('/api/project/source/preview', json=body)
        self.assertEqual(unresolved.status_code, 200, unresolved.text)
        self.assertFalse(unresolved.json()['ready'])
        for value in (SECRET, ROTATED):
            self.assertNotIn(value, unresolved.text)
        body['choices'] = {'/title': 'local'}
        preview = client.post('/api/project/source/preview', json=body)
        self.assertTrue(preview.json()['ready'], preview.text)
        self.assertNotIn(ROTATED, preview.text)
        # Failure after preparing recoveries must not commit a resolved secret or
        # partial candidate; the SQL transaction owns resolution and recovery.
        from sqlite3 import OperationalError
        counts = fixtures.SourceReconciliationTests.counts(self, app)
        before = app.state.store.snapshot()
        recover = app.state.store._recover
        calls = []
        def fail_final(*args, **kwargs):
            calls.append(True)
            if len(calls) == 3:
                raise OperationalError('forced final recovery rollback')
            return recover(*args, **kwargs)
        with patch.object(app.state.store, '_recover', side_effect=fail_final):
            failed = client.post('/api/project/source/stage', json=body)
        self.assertEqual(len(calls), 3)
        self.assertEqual(failed.status_code, 503, failed.text)
        self.assertNotIn(ROTATED, failed.text)
        self.assertEqual(app.state.store.snapshot(), before)
        self.assertEqual(fixtures.SourceReconciliationTests.counts(self, app), counts)
        reply = client.post('/api/project/source/stage', json=body)
        self.assertEqual(reply.status_code, 200, reply.text)
        self.assertEqual(app.state.store.snapshot()['draft']['tags'][-1]['initial'], ROTATED)

    def test_invalid_references_and_missing_destination_reject_without_mutation(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        app, client, files = self.setup_source(root)
        body = prepare_source_request(files, app.state.project_instance, 'Check refs').model_dump()
        for change in ('provider', 'plaintext', 'legacy', 'missing', 'type'):
            bad = deepcopy(body)
            if change == 'provider': bad['source']['secret_references']['CameraToken'] = 'env:HOME'
            elif change == 'plaintext': bad['source']['project']['tags'][-1]['initial'] = SECRET
            elif change == 'legacy': bad['source']['version'] = 2
            elif change == 'missing': bad['source']['secret_references']['Missing'] = 'destination-tag-initial'
            else: bad['source']['project']['tags'][-1].update(type='number', initial=0.0)
            before = app.state.store.snapshot()
            reply = client.post('/api/project/source/preview', json=bad)
            self.assertEqual(reply.status_code, 422, reply.text)
            self.assertNotIn(SECRET, reply.text)
            self.assertEqual(app.state.store.snapshot(), before)
        state = app.state.store.snapshot()
        project = deepcopy(state['draft']); project['tags'].pop()
        client.put('/api/project/draft', json=dict(expected_revision=state['draft_revision'], project=project)).raise_for_status()
        body.update(expected_revision=app.state.store.snapshot()['draft_revision'], reconciliation='merge')
        before = app.state.store.snapshot()
        for route in ('preview', 'stage'):
            reply = client.post('/api/project/source/' + route, json=body)
            self.assertEqual(reply.status_code, 422, reply.text)
            self.assertEqual(app.state.store.snapshot(), before)
        for names in (['Missing'], ['Dose'], ['CameraToken', 'CameraToken']):
            target = root / ('invalid-' + str(len(names)))
            with self.assertRaises(ValueError):
                export_source((root / 'source.sqlite3'), target, secret_tags=names)
            self.assertFalse(target.exists())
