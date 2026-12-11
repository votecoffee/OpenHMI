"""Reviewed extension metadata against production JS, strict models and SQL."""
import tempfile
from copy import deepcopy
from contextlib import closing
import json
import sqlite3
from pathlib import Path
import unittest

from pydantic import ValidationError

from openhmi.control_extensions import (
    numeric_stepper_contract, validate_numeric_stepper, numeric_stepper_dependencies,
)
from openhmi.projects import ProjectStore
from openhmi.project_models import Project, SaveRequest
from openhmi.screens import referenced_tags, expanded_controls
from tests.test_frontend_contract import frontend
from openhmi.control_extension_models import migrate_numeric_stepper_properties, numeric_stepper_requirement
from fastapi.testclient import TestClient
from openhmi.server import create_app


class ControlExtensionTests(unittest.TestCase):
    def test_http_save_and_package_import_preserve_pins_and_reject_future_versions(self):
        app = create_app()
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory = lambda *_: self.fail('Extension validation must not connect')
        client = TestClient(app)
        self.addCleanup(client.close)
        control = dict(kind='stepper', id='dose', label='Dose', tag='Dose', step=0.25)
        state = client.get('/api/project').json()
        candidate = dict(title='Versioned extension', controls=[control],
                         tags=[dict(name='Dose', type='number', writable=True, initial=0.0)])
        saved = client.put('/api/project/draft', json=dict(project=candidate, expected_revision=state['draft_revision']))
        self.assertEqual(saved.status_code, 200, saved.text)
        state = client.get('/api/project').json()
        self.assertEqual(state['draft']['controls'][0]['extension'], numeric_stepper_requirement().model_dump())
        package = client.post('/api/control-packages/export', json=dict(
            project_instance=state['project_instance'], expected_revision=state['draft_revision'],
            screen='overview', selected_ids=['dose']))
        self.assertEqual(package.status_code, 200, package.text)
        self.assertEqual(package.json()['controls'][0]['extension'], state['draft']['controls'][0]['extension'])
        imported = client.post('/api/control-packages/import', json=dict(
            project_instance=state['project_instance'], expected_revision=state['draft_revision'], package=package.json()))
        self.assertEqual(imported.status_code, 200, imported.text)
        state = client.get('/api/project').json()
        self.assertEqual(len(state['draft']['controls']), 2)
        for item in state['draft']['controls']:
            self.assertEqual(item['extension'], numeric_stepper_requirement().model_dump())
        before = app.state.store.snapshot()
        for changes in ({'revision': 2}, {'contract_version': 2}, {'id': 'missing.control'}):
            with self.subTest(requirement=changes):
                bad = deepcopy(state['draft'])
                bad['controls'][0]['extension'].update(changes)
                denied = client.put('/api/project/draft', json=dict(project=bad, expected_revision=state['draft_revision']))
                self.assertEqual(denied.status_code, 422, denied.text)
                fragment = package.json()
                fragment['controls'][0]['extension'].update(changes)
                for endpoint in ('preview', 'import'):
                    denied = client.post('/api/control-packages/' + endpoint, json=dict(
                        project_instance=state['project_instance'], expected_revision=state['draft_revision'], package=fragment))
                    self.assertEqual(denied.status_code, 422, denied.text)
                self.assertEqual(app.state.store.snapshot(), before)

    def test_opening_incompatible_database_rejects_without_rewriting_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'unsupported.sqlite3'
            store = ProjectStore(path)
            state = store.snapshot()
            store.close()
            control = validate_numeric_stepper(dict(kind='stepper', id='dose', label='Dose', tag='Dose'))
            control['extension']['revision'] = 2
            state['draft']['controls'] = [control]
            encoded = json.dumps(state)
            with closing(sqlite3.connect(path)) as db:
                db.execute('UPDATE project SET state=? WHERE id=1', (encoded,))
                db.commit()
            with self.assertRaises(ValidationError):
                ProjectStore(path)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('SELECT state FROM project WHERE id=1').fetchone()[0], encoded)
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0], 'ok')

    def test_legacy_migration_is_explicit_independent_and_idempotent(self):
        old = dict(kind='stepper', id='old', label='Legacy', tag='Dose', minimum=0, maximum=100, decimals=0)
        before = deepcopy(old)
        migrated = migrate_numeric_stepper_properties(old)
        self.assertEqual(old, before)
        self.assertEqual(migrated['extension'], numeric_stepper_requirement().model_dump())
        normalized = validate_numeric_stepper(migrated)
        browser = frontend('control_extension', migrations=[old, normalized])
        for result in browser:
            self.assertTrue(result['unchanged'])
            self.assertEqual(validate_numeric_stepper(result['control']), normalized)
        self.assertEqual(validate_numeric_stepper(normalized), normalized)
        migrated['extension']['revision'] = 99
        self.assertEqual(validate_numeric_stepper(old)['extension']['revision'], 1)

    def test_legacy_requirements_normalize_every_control_location(self):
        old = dict(kind='stepper', id='legacy', label='Legacy', tag='Dose', step=0.25)
        raw = dict(title='Legacy locations', controls=[old],
                   screens=[dict(id='detail', title='Detail', controls=[old])],
                   faceplates=[dict(id='dosing', name='Dosing', controls=[old])])
        original = deepcopy(raw)
        project = Project.model_validate(raw).model_dump()
        for item in [project['controls'][0], project['screens'][0]['controls'][0],
                     project['faceplates'][0]['controls'][0]]:
            self.assertEqual(item['extension'], numeric_stepper_requirement().model_dump())
            self.assertEqual(item['step'], 0.25)
            browser = frontend('control_extension', control=item)
            self.assertEqual(browser['project']['controls'][0]['extension'], item['extension'])
        self.assertEqual(raw, original)

    def test_explicit_incompatible_saved_requirements_are_not_downgraded(self):
        base = validate_numeric_stepper(dict(kind='stepper', id='dose', label='Dose', tag='Dose'))
        pin = base['extension']
        invalid = [None, {}, {**pin, 'id': 'unknown.component'}, {**pin, 'contract_version': 2},
                   {**pin, 'revision': 2}, {**pin, 'revision': 0}, {**pin, 'revision': True},
                   {**pin, 'revision': 1.0}, {**pin, 'revision': '1'}, {**pin, 'extra': 'module.py'}]
        controls = [{**base, 'extension': requirement} for requirement in invalid]
        results = frontend('control_extension', migrations=controls)
        for control, result in zip(controls, results):
            with self.subTest(requirement=control['extension']):
                with self.assertRaises(ValidationError):
                    validate_numeric_stepper(control)
                # JSON/JS has a single number type, so 1.0 is indistinguishable
                # from 1 there; strict Python validation still rejects it.
                if type(control['extension']) is dict and type(control['extension'].get('revision')) is float:
                    continue
                self.assertIn('incompatible', result['error'])
                self.assertTrue(result['unchanged'])
                rendered = frontend('control_extension', control=control)
                self.assertEqual(rendered['project']['controls'][0]['extension'], control['extension'])
                self.assertIn('Numeric Stepper unavailable', rendered['html'])
                self.assertNotIn('<form', rendered['html'])

    def test_manifest_schema_and_actual_palette_agree(self):
        browser = frontend('control_extension')
        contract = numeric_stepper_contract()
        self.assertEqual(browser['manifest'], contract['manifest'])
        fields = contract['schema']['properties']
        for field in contract['manifest']['binding_fields'] + contract['manifest']['write_fields']:
            self.assertIn(field, fields)
        control = browser['project']['controls'][0]
        self.assertEqual(validate_numeric_stepper(control)['step'], fields['step']['default'])
        self.assertEqual(browser['paletteDefaults']['step'], fields['step']['default'])
        self.assertIn('data-control="stepper"', browser['html'])
        self.assertIn('COMM LOSS', browser['html'])

    def test_incompatible_registrations_fail_before_render(self):
        result = frontend('control_extension', invalid=[
            {'contract_version': 2}, {'revision': 2}, {'id': 'unknown.control'},
            {'component': 'Missing'}, {'binding_fields': ['tag']},
            {'write_fields': ['maximum_tag']}, {'services': []}, {'extra': True},
        ])
        self.assertTrue(all('Missing or incompatible' in error for error in result['errors']))
        self.assertTrue(all('Incomplete control extension' in error for error in result['incomplete']))
        self.assertTrue(result['reorderedAccepted'])

    def test_edited_values_dependencies_and_sql_reopen(self):
        control = dict(kind='stepper', id='dose', label='剂量', tag='Dose', unit='公斤',
                       decimals=0, minimum=-10.0, maximum=25.0, step=0.25,
                       minimum_tag='Low', maximum_tag='High', visible_tag='Visible',
                       enabled_tag='Ready', color_tag='Ready', active_color='#333333',
                       security_groups=['Operators'])
        result = frontend('control_extension', control=control)
        normalized = validate_numeric_stepper(control)
        self.assertEqual(validate_numeric_stepper(result['project']['controls'][0]), normalized)
        self.assertEqual(numeric_stepper_dependencies(control), ['Dose', 'Low', 'High', 'Visible', 'Ready'])
        self.assertEqual(set(numeric_stepper_dependencies(control)), referenced_tags(control))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'extension.sqlite3'
            store = ProjectStore(path)
            try:
                project = Project.model_validate(result['project'])
                store.save(SaveRequest(project=project, expected_revision=store.snapshot()['draft_revision']))
            finally:
                store.close()
            reopened = ProjectStore(path)
            try:
                saved = reopened.snapshot()['draft']['controls'][0]
                self.assertEqual(saved, normalized)
                self.assertEqual(numeric_stepper_dependencies(saved), numeric_stepper_dependencies(control))
                self.assertIn('剂量', frontend('control_extension', control=saved)['html'])
            finally:
                reopened.close()

    def test_legacy_defaults_and_strict_unknown_fields(self):
        old = dict(kind='stepper', id='legacy', label='Legacy', tag='$.Setpoint')
        normalized = validate_numeric_stepper(old)
        self.assertEqual(normalized['step'], 1)
        self.assertEqual(numeric_stepper_dependencies(old), ['$.Setpoint'])
        with self.assertRaises(ValidationError):
            validate_numeric_stepper({**old, 'module': 'unknown.py'})
        # Returned schema/metadata cannot change the next caller's contract.
        contract = numeric_stepper_contract()
        contract['manifest']['binding_fields'].clear()
        self.assertIn('tag', numeric_stepper_contract()['manifest']['binding_fields'])

    def test_udt_binding_fields_match_browser_and_acquisition(self):
        control = validate_numeric_stepper(dict(kind='stepper', id='dose', label='Dose',
            tag='$.Setpoint', minimum_tag='$.Low', maximum_tag='$.High',
            enabled_tag='$.Ready', visible_tag='$.Visible', color_tag='$.Color'))
        project = Project.model_validate(dict(title='UDT fixture',
            faceplates=[dict(id='dosing', name='Dosing', controls=[control])],
            controls=[dict(kind='faceplate', id='station', label='Station', template='dosing', root_tag='Station')])).model_dump()
        backend = expanded_controls(project)[0]
        browser = frontend('faceplates', project=project, screen='overview')[0]
        for field in numeric_stepper_contract()['manifest']['binding_fields']:
            self.assertEqual(backend[field], browser[field])
        self.assertEqual(referenced_tags(backend),
                         {tag.replace('$.', 'Station.') for tag in numeric_stepper_dependencies(control)})
