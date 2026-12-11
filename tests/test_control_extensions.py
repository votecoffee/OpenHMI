"""Reviewed extension metadata against production JS, strict models and SQL."""
import tempfile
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


class ControlExtensionTests(unittest.TestCase):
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
