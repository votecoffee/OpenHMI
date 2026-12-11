"""Source v2/base/choices through the shared merger and real authorized SQL/HTTP."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
from pydantic import ValidationError
from openhmi.canvas import CanvasImages
from openhmi.project_source import ProjectSource, export_source, json_bytes, read_json
from openhmi.project_diff import digest
from openhmi.source_transfer import prepare_source_request
from openhmi.security_routes import SecurityChange
from tests import test_source_reconciliation as fixtures
from tests.test_security import bootstrap, PASSWORD

ROOT = Path(__file__).resolve().parents[1]


class SourceMergeTests(unittest.TestCase):
    # Reuse the SQL/asset fixture without inheriting/discovering its test cases.
    fixture = fixtures.SourceReconciliationTests.fixture
    counts = fixtures.SourceReconciliationTests.counts

    def setup_source(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        return root, *self.fixture(root)

    def save(self, client, project):
        state = client.get('/api/project').json()
        reply = client.put('/api/project/draft', json=dict(project=project, expected_revision=state['draft_revision']))
        self.assertEqual(reply.status_code, 200, reply.text)
        return client.get('/api/project').json()

    def request(self, app, body):
        request = deepcopy(body)
        request['reconciliation'] = 'merge'
        request['choices'] = {}
        request['expected_revision'] = app.state.store.snapshot()['draft_revision']
        return request

    def test_v2_base_integrity_and_v1_strict_compatibility(self):
        root, app, client, _, body, _, _ = self.setup_source()
        source = export_source(root / 'source.sqlite3', root / 'new-export')
        self.assertEqual(source.version, 2)
        source.project.title = 'Edited object'
        self.assertNotEqual(source.base_project.title, source.project.title)
        self.assertEqual(digest(source.base_project.model_dump()), source.base_hash)
        for field, value in [('base_project', None), ('base_hash', '0' * 64)]:
            bad = deepcopy(body['source']); bad[field] = value
            with self.assertRaises(ValidationError):
                ProjectSource.model_validate(bad)
        legacy = deepcopy(body)
        legacy['source']['version'] = 1
        legacy['source'].pop('base_project')
        self.assertEqual(client.post('/api/project/source/preview', json=legacy).status_code, 200)
        legacy['reconciliation'] = 'merge'
        self.assertEqual(client.post('/api/project/source/preview', json=legacy).status_code, 422)
        legacy['reconciliation'] = 'strict'
        self.assertEqual(client.post('/api/project/source/stage', json=legacy).status_code, 200)

    def test_cli_reports_missing_merge_revision_and_legacy_base_without_creating_output(self):
        root, app, _, source, _, _, _ = self.setup_source()
        manifest = source / 'project.openhmi.json'
        legacy = read_json(manifest.read_bytes()); legacy['version'] = 1; legacy.pop('base_project')
        manifest.write_bytes(json_bytes(legacy))
        original = manifest.read_bytes()
        output = root / 'invalid-merge.json'
        args = [sys.executable, '-m', 'openhmi.source_cli', 'prepare', str(source), '--merge',
                '--project-instance', app.state.project_instance, '--reason', 'Reject missing base', '--output', str(output)]
        self.assertEqual(subprocess.run(args, cwd=ROOT, capture_output=True, timeout=30).returncode, 2)
        args.extend(['--expected-revision', str(legacy['base_revision'])])
        rejected = subprocess.run(args, cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(rejected.returncode, 1)
        diagnostic = json.loads(rejected.stdout)['diagnostics'][0]
        self.assertEqual(diagnostic['code'], 'source.prepare.schema')
        self.assertIn('source v2/v3 base snapshot', diagnostic['message'])
        self.assertFalse(output.exists())
        self.assertEqual(manifest.read_bytes(), original)

    def test_cli_independent_merge_stages_both_edits_and_retains_original_base_local_server_and_result(self):
        root, app, client, source, body, _, _ = self.setup_source()
        current = deepcopy(app.state.store.snapshot()['draft'])
        current['controls'][0]['unit'] = 'mm'
        state = self.save(client, current)
        output = root / 'merge-request.json'
        cli = subprocess.run([sys.executable, '-m', 'openhmi.source_cli', 'prepare', str(source),
            '--merge', '--expected-revision', str(state['draft_revision']),
            '--project-instance', app.state.project_instance, '--reason', 'Independent source merge',
            '--output', str(output)], cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(cli.returncode, 0, cli.stderr.decode())
        request = read_json(output.read_bytes())
        before, counts = app.state.store.snapshot(), self.counts(app)
        preview = client.post('/api/project/source/preview', json=request)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertTrue(preview.json()['ready'])
        self.assertEqual(preview.json()['conflicts'], [])
        self.assertEqual(app.state.store.snapshot(), before)
        with patch.object(app.state.driver, 'configure', side_effect=AssertionError('No Apply')):
            staged = client.post('/api/project/source/stage', json=request)
        self.assertEqual(staged.status_code, 200, staged.text)
        after = app.state.store.snapshot()
        self.assertEqual(after['draft']['title'], body['source']['project']['title'])
        self.assertEqual(after['draft']['controls'][0]['unit'], 'mm')
        self.assertEqual(after['active'], before['active'])
        self.assertTrue(app.state.driver.plc_hold)
        self.assertEqual(self.counts(app), (counts[0] + 1, counts[1] + 3, counts[2]))
        recoveries = staged.json()['preserved_recoveries']
        retained = app.state.store.recovery(recoveries['source'])
        self.assertEqual(retained['base'], body['source']['base_project'])
        self.assertEqual(retained['base_revision'], body['source']['base_revision'])
        self.assertEqual(retained['local'], body['source']['project'])
        self.assertEqual(app.state.store.recovery(recoveries['server'])['local'], before['draft'])
        self.assertEqual(app.state.store.recovery(recoveries['merged'])['local'], after['draft'])
        self.assertEqual(preview.json()['candidate_hash'], staged.json()['candidate_hash'])
        self.assertEqual(preview.json()['candidate_project'], after['draft'])

    def test_overlaps_require_every_choice_retain_additions_and_reject_stale_or_unknown_choices(self):
        root, app, client, source, body, _, _ = self.setup_source()
        current = deepcopy(app.state.store.snapshot()['draft'])
        current['title'] = 'Current server title'
        current['controls'].append(dict(kind='label', id='server_note', label='Server addition'))
        self.save(client, current)
        request = self.request(app, body)
        before, counts = app.state.store.snapshot(), self.counts(app)
        bytes_before = (source / 'project.openhmi.json').read_bytes()
        preview = client.post('/api/project/source/preview', json=request)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertFalse(preview.json()['ready'])
        self.assertIsNone(preview.json()['candidate_project'])
        paths = {row['path'] for row in preview.json()['conflicts']}
        self.assertIn('/title', paths)
        self.assertIn('/controls/@order', paths)
        self.assertEqual(client.post('/api/project/source/stage', json=request).status_code, 409)
        self.assertEqual(app.state.store.snapshot(), before)
        self.assertEqual(self.counts(app), counts)
        request['choices'] = {'/not-a-conflict': 'local'}
        self.assertEqual(client.post('/api/project/source/preview', json=request).status_code, 422)
        request['choices'] = {path: 'current' for path in paths}
        request['choices']['/title'] = 'local'
        choices = root / 'choices.json'
        choices.write_bytes(json_bytes(request['choices']))
        output = root / 'chosen-request.json'
        args = [sys.executable, '-m', 'openhmi.source_cli', 'prepare', str(source), '--merge',
            '--expected-revision', str(request['expected_revision']), '--project-instance', app.state.project_instance,
            '--reason', 'Review overlapping merge', '--choices', str(choices), '--output', str(output)]
        prepared = subprocess.run(args, cwd=ROOT, capture_output=True, timeout=30)
        self.assertEqual(prepared.returncode, 0, prepared.stderr.decode())
        self.assertEqual(read_json(output.read_bytes())['choices'], request['choices'])
        # An empty list is not an empty choice map and must not be discarded.
        choices.write_bytes(b'[]')
        invalid = root / 'invalid-request.json'
        args[-1] = str(invalid)
        self.assertEqual(subprocess.run(args, cwd=ROOT, capture_output=True, timeout=30).returncode, 1)
        self.assertFalse(invalid.exists())
        ready = client.post('/api/project/source/preview', json=request)
        self.assertTrue(ready.json()['ready'], ready.text)
        stale = deepcopy(request); stale['expected_revision'] -= 1
        self.assertEqual(client.post('/api/project/source/stage', json=stale).status_code, 409)
        staged = client.post('/api/project/source/stage', json=request)
        self.assertEqual(staged.status_code, 200, staged.text)
        draft = app.state.store.snapshot()['draft']
        self.assertEqual(draft['title'], body['source']['project']['title'])
        self.assertEqual({row['id'] for row in draft['controls']}, {'value', 'server_note', 'photo'})
        self.assertEqual((source / 'project.openhmi.json').read_bytes(), bytes_before)

    def range_request(self, root, app, client, *, binding=False):
        current = deepcopy(app.state.store.snapshot()['draft'])
        current['tags'][0]['writable'] = True
        if not binding:
            current['controls'][0] = dict(kind='input', id='value', label='Dose', tag='Dose', minimum=0, maximum=100)
        self.save(client, current)
        source = root / 'range-source'
        export_source(root / 'source.sqlite3', source)
        manifest = source / 'project.openhmi.json'
        local = read_json(manifest.read_bytes())
        if binding:
            local['project']['controls'][0] = dict(kind='stepper', id='value', label='Dose', tag='Dose')
            current = deepcopy(app.state.store.snapshot()['draft']); current['tags'][0]['writable'] = False
        else:
            local['project']['controls'][0]['minimum'] = 80
            current = deepcopy(app.state.store.snapshot()['draft']); current['controls'][0]['maximum'] = 50
        manifest.write_bytes(json_bytes(local))
        self.save(client, current)
        return prepare_source_request(source, app.state.project_instance, 'Validate combination',
            app.state.store.snapshot()['draft_revision'], reconciliation='merge').model_dump()

    def test_individually_valid_range_changes_produce_nonstaging_merge_diagnostics(self):
        root, app, client, _, _, _, _ = self.setup_source()
        request = self.range_request(root, app, client)
        before, counts = app.state.store.snapshot(), self.counts(app)
        preview = client.post('/api/project/source/preview', json=request)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertFalse(preview.json()['ready'])
        self.assertEqual(preview.json()['diagnostics'][0]['code'], 'source.merge.schema')
        self.assertIsNone(preview.json()['candidate_project'])
        self.assertEqual(client.post('/api/project/source/stage', json=request).status_code, 409)
        self.assertEqual(app.state.store.snapshot(), before)
        self.assertEqual(self.counts(app), counts)

    def test_combined_write_binding_is_checked_against_merged_tag_configuration(self):
        root, app, client, _, _, _, _ = self.setup_source()
        request = self.range_request(root, app, client, binding=True)
        before = app.state.store.snapshot()
        preview = client.post('/api/project/source/preview', json=request)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertFalse(preview.json()['ready'])
        self.assertEqual(preview.json()['diagnostics'][0]['code'], 'source.merge.binding')
        self.assertEqual(client.post('/api/project/source/stage', json=request).status_code, 409)
        self.assertEqual(app.state.store.snapshot(), before)

    def test_security_permission_applies_to_resolved_candidate(self):
        _, app, client, _, body, _, _ = self.setup_source()
        body['source']['project']['identity_publication']['username_tag'] = 'LocalDisabledTag'
        current = deepcopy(app.state.store.snapshot()['draft'])
        current['identity_publication']['username_tag'] = 'CurrentDisabledTag'
        self.save(client, current)
        bootstrap(app)
        security = app.state.security
        for data in [dict(operation='group', name='Editors', permissions=['project.edit']),
                     dict(operation='user', name='editor', groups=['Editors'], password=PASSWORD)]:
            security.change(SecurityChange(**data, expected_version=security.snapshot()['version'], reason='Synthetic merge authorization'), 'fixture')
        client.post('/api/security/login', json=dict(name='editor', password=PASSWORD)).raise_for_status()
        request = self.request(app, body)
        request['choices'] = {'/identity_publication/username_tag': 'local'}
        before = app.state.store.snapshot()
        self.assertEqual(client.post('/api/project/source/preview', json=request).status_code, 403)
        self.assertEqual(app.state.store.snapshot(), before)
        request['choices'] = {'/identity_publication/username_tag': 'current'}
        preview = client.post('/api/project/source/preview', json=request)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertTrue(preview.json()['ready'])

    def test_merged_result_failure_rolls_back_and_discarded_local_image_remains_recoverable(self):
        _, app, client, _, body, local_image, _ = self.setup_source()
        raw = BytesIO(); Image.new('RGB', (8, 6), '#224466').save(raw, format='PNG')
        remote_image = CanvasImages(app.state.store).put(raw.getvalue(), 'Server image')
        current = deepcopy(app.state.store.snapshot()['draft'])
        current['controls'].append(dict(kind='image', id='photo', label='Server image', image=remote_image))
        self.save(client, current)
        request = self.request(app, body)
        preview = client.post('/api/project/source/preview', json=request)
        self.assertFalse(preview.json()['ready'])
        request['choices'] = {row['path']: 'current' for row in preview.json()['conflicts']}
        before, counts = app.state.store.snapshot(), self.counts(app)
        recover = app.state.store._recover
        def fail_merged(db, base, local, revision, reason, identity):
            if reason.startswith('Merged source result:'):
                raise sqlite3.OperationalError('Synthetic merged recovery failure')
            return recover(db, base, local, revision, reason, identity)
        with patch.object(app.state.store, '_recover', side_effect=fail_merged):
            failed = client.post('/api/project/source/stage', json=request)
        self.assertEqual(failed.status_code, 503, failed.text)
        self.assertEqual(app.state.store.snapshot(), before)
        self.assertEqual(self.counts(app), counts)
        self.assertEqual(failed.headers['x-openhmi-audit-status'], 'uncertain')
        # Explicitly retry only after the unchanged SQL state was verified above.
        staged = client.post('/api/project/source/stage', json=request)
        self.assertEqual(staged.status_code, 200, staged.text)
        self.assertEqual(app.state.store.snapshot()['draft']['controls'][-1]['image'], remote_image)
        with app.state.store._lock:
            self.assertIsNotNone(app.state.store._db.execute('SELECT 1 FROM canvas_image WHERE id=?', (local_image,)).fetchone())
        source_copy = app.state.store.recovery(staged.json()['preserved_recoveries']['source'])
        self.assertEqual(source_copy['local']['controls'][-1]['image'], local_image)
