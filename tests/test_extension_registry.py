"""Two reviewed controls through shared public APIs and real saved models."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError
from openhmi.control_extensions import control_extension_contracts, control_extension_contract, validate_control_extension, control_extension_dependencies
from openhmi.project_models import Project, SaveRequest
from openhmi.projects import ProjectStore
from openhmi.screens import expanded_controls, referenced_tags
from openhmi.server import create_app
from tests.test_frontend_contract import frontend


class ExtensionRegistryTests(unittest.TestCase):
    def test_both_public_contracts_match_actual_factories_and_schemas(self):
        contracts = control_extension_contracts()
        self.assertEqual({item['manifest']['kind'] for item in contracts}, {'stepper', 'led_display'})
        for contract in contracts:
            manifest = contract['manifest']
            result = frontend('control_extension', kind=manifest['kind'])
            self.assertEqual(result['manifest'], manifest)
            for field in manifest['binding_fields'] + manifest['write_fields'] + manifest['editor_fields']:
                self.assertIn(field, contract['schema']['properties'])
            self.assertTrue(set(manifest['write_fields']) <= set(manifest['binding_fields']))
            self.assertEqual(validate_control_extension(manifest['kind'], result['project']['controls'][0])['extension'],
                             {key: manifest[key] for key in ('id', 'contract_version', 'revision')})
            for key, value in manifest['default_values'].items():
                self.assertEqual(contract['schema']['properties'][key]['default'], value)
                self.assertEqual(result['paletteDefaults'][key], value)
            self.assertTrue(result['reorderedAccepted'])
        contracts[0]['manifest']['binding_fields'].clear()
        self.assertIn('tag', control_extension_contracts()[0]['manifest']['binding_fields'])
        with self.assertRaisesRegex(ValueError, 'Unknown reviewed'):
            control_extension_contract('missing')

    def test_readonly_registration_rejects_changed_manifest_and_invalid_requirements(self):
        invalid = [{'revision': 2}, {'kind': 'missing'}, {'id': 'openhmi.numeric-stepper'},
                   {'write_fields': ['tag']}, {'editor_fields': []}, {'default_values': {'digits': 7}}]
        result = frontend('control_extension', kind='led_display', invalid=invalid)
        self.assertTrue(all('Missing or incompatible' in error for error in result['errors']))
        self.assertTrue(all('Incomplete control extension' in error for error in result['incomplete']))
        self.assertEqual(result['manifest']['write_fields'], [])
        control = result['project']['controls'][0]
        for change in ({'id': 'openhmi.numeric-stepper'}, {'revision': 2}, {'contract_version': 2}, {'extra': 'code.py'}):
            bad = deepcopy(control)
            bad['extension'].update(change)
            with self.assertRaises(ValidationError):
                validate_control_extension('led_display', bad)
            rendered = frontend('control_extension', kind='led_display', control=bad)
            self.assertIn('LED Display unavailable', rendered['html'])
            self.assertNotIn('<svg', rendered['html'])
            self.assertEqual(rendered['project']['controls'][0]['extension'], bad['extension'])

    def test_led_nondefault_sql_reopen_udt_and_quality(self):
        raw = dict(kind='led_display', id='readout', label='温度', tag='$.Value', unit='度',
                   digits=8, decimals=0, enabled_tag='$.Ready', visible_tag='$.Visible', color_tag='$.Alarm')
        original = deepcopy(raw)
        control = validate_control_extension('led_display', raw)
        result = frontend('control_extension', kind='led_display', control=control)
        self.assertEqual(result['project']['controls'][0], control)
        self.assertEqual(raw, original)
        project = Project.model_validate(dict(title='Readout', controls=[control],
            faceplates=[dict(id='sensor', name='Sensor', controls=[control])],
            screens=[dict(id='detail', title='Detail', controls=[dict(kind='faceplate', id='sensor1', label='Sensor', template='sensor', root_tag='Sensor')])]))
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'registry.sqlite3'
            store = ProjectStore(path)
            try:
                store.save(SaveRequest(project=project, expected_revision=store.snapshot()['draft_revision']))
            finally:
                store.close()
            reopened = ProjectStore(path)
            try:
                self.assertEqual(reopened.snapshot()['draft'], project.model_dump())
            finally:
                reopened.close()
        resolved = expanded_controls(project.model_dump(), 'detail')[0]
        browser = frontend('faceplates', project=project.model_dump(), screen='detail')[0]
        for field in control_extension_contract('led_display')['manifest']['binding_fields']:
            self.assertEqual(resolved[field], browser[field])
        self.assertEqual(referenced_tags(resolved), {tag.replace('$.', 'Sensor.') for tag in control_extension_dependencies('led_display', control)})
        reading = {**control, 'tag': 'Value'}
        good = frontend('control_extension', kind='led_display', control=reading, live={'connected': True, 'values': {'Value': 42}})
        self.assertIn('温度 42 度', good['html'])
        stale = frontend('control_extension', kind='led_display', control=reading,
                         live={'connected': True, 'values': {'Value': 42}, 'samples': {'Value': {'quality': 'stale'}}})
        self.assertIn('STALE DATA', stale['html'])
        self.assertNotIn('<svg', stale['html'])

    def test_led_http_portable_roundtrip_and_rejected_draft_leave_state_unchanged(self):
        app = create_app()
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory = lambda *_: self.fail('Control packages must not connect')
        client = TestClient(app)
        self.addCleanup(client.close)
        state = client.get('/api/project').json()
        project = dict(title='LED package', tags=[dict(name='Value', type='number', initial=12.5)],
                       controls=[dict(kind='led_display', id='reading', label='Readout', tag='Value', digits=7, decimals=2)])
        saved = client.put('/api/project/draft', json=dict(project=project, expected_revision=state['draft_revision']))
        self.assertEqual(saved.status_code, 200, saved.text)
        state = client.get('/api/project').json()
        identity = dict(project_instance=state['project_instance'], expected_revision=state['draft_revision'])
        exported = client.post('/api/control-packages/export', json={**identity, 'screen': 'overview', 'selected_ids': ['reading']})
        self.assertEqual(exported.status_code, 200, exported.text)
        imported = client.post('/api/control-packages/import', json={**identity, 'package': exported.json()})
        self.assertEqual(imported.status_code, 200, imported.text)
        state = client.get('/api/project').json()
        self.assertEqual(len(state['draft']['controls']), 2)
        self.assertEqual(state['draft']['controls'][0]['extension'], state['draft']['controls'][1]['extension'])
        before = app.state.store.snapshot()
        state['draft']['controls'][0]['extension']['revision'] = 2
        denied = client.put('/api/project/draft', json=dict(project=state['draft'], expected_revision=state['draft_revision']))
        self.assertEqual(denied.status_code, 422)
        bad_package = exported.json()
        bad_package['controls'][0]['extension']['id'] = 'missing.control'
        denied = client.post('/api/control-packages/import', json={**identity, 'expected_revision': state['draft_revision'], 'package': bad_package})
        self.assertEqual(denied.status_code, 422)
        self.assertEqual(app.state.store.snapshot(), before)
