"""Tag authoring retains real saved models and a separate browser dependency graph."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class TagManagerContractTests(unittest.TestCase):
    def test_catalog_identity_saved_values_and_tag_panel_boundary(self):
        project = Project.model_validate(dict(title='Tags', controls=[], connections=[
            dict(id='offline', name='Disabled fixture', path='offline-only/0', enabled=False),
        ], tags=[
            dict(name='Ready', type='boolean', initial=False),
            dict(name='Count', type='integer', initial=0),
            dict(name='Caption', type='string', initial='001设备'),
            dict(name='Unit', type='struct', members={'Status.Ready': 'boolean', 'Count': 'integer'},
                 initial={'Status': {'Ready': False}, 'Count': 0}, udt_type='UnitType'),
            dict(name='Scaled', type='number', connection='offline', address='Level', scale=2.0, offset=-1.0),
        ]))
        result = frontend('tag_manager', project=project.model_dump(), catalog={'tags': [
            {'name': 'Ready', 'type': 'boolean', 'writable': True},
            {'name': 'Builtin', 'type': 'number', 'writable': False},
        ]})
        self.assertTrue(result['compatible'])
        self.assertEqual(Project.model_validate(result['project']), project)
        tags = {tag['name']: tag for tag in result['catalog']['tags']}
        self.assertEqual(len(tags), len(result['catalog']['tags']))
        self.assertFalse(tags['Ready']['writable'])
        self.assertTrue(tags['Count']['integer'])
        self.assertFalse(tags['Scaled']['unscaled'])
        self.assertIn('Unit.Status.Ready', tags)
        self.assertIn('Builtin', tags)
        for text in ('Tag manager', 'Disabled fixture', 'UnitType', 'Scaled scale', 'Caption writable'):
            self.assertIn(text, result['html'])
        for forbidden in ('engineering.jsx', 'history-export.jsx', 'canvas.jsx', 'runtime-api.mjs'):
            self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies']), forbidden)
        self.assertTrue(any(path.endswith('/engineering-api.mjs') for path in result['dependencies']))

    def test_pure_catalog_has_no_import_dependencies(self):
        result = frontend('engineering_catalog', project=Project(title='Empty', controls=[]).model_dump(), catalog={'tags': []})
        self.assertEqual(result['catalog']['screens'], [{'id': 'overview', 'title': 'Overview', 'popup': False}])
        self.assertEqual(result['dependencies'], ['frontend/engineering-catalog.mjs'])
