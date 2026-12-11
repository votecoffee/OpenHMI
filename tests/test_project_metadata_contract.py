"""Pure project metadata and focused alarm settings retain saved contracts."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class ProjectMetadataContractTests(unittest.TestCase):
    def test_nondefault_metadata_alarm_guidance_flags_and_panel_composition(self):
        project = Project.model_validate(dict(title='Settings', controls=[], update_ms=750, alarm_history_limit=77,
            theme=dict(version=1, density='dense', surface='light', text_scale=1.1, station_name='设备'),
            tags=[dict(name='MetadataWord', type='integer', initial=0)],
            screens=[dict(id='details', title='Details'), dict(id='popup', title='Hidden popup', popup=True)],
            alarms=[dict(id='fault', tag='MetadataWord', trigger_type='bit', trigger_value=32, message='设备 fault',
                         cause='Review code', response='1. Stop safely.\n2. Inspect sensor.', related_screen='details',
                         priority=1, ack_required=False, enabled=False)],
            languages=[dict(code='en', name='English', flag='us', direction='ltr',
                            translations={'alarm.fault.response': '恢复步骤'})]))
        result = frontend('project_metadata', project=project.model_dump(), catalog={
            'tags': [{'name': 'MetadataWord'}], 'flags': ['us'], 'screens': [
                {'id': 'details', 'title': 'Details', 'popup': False}, {'id': 'popup', 'title': 'Hidden popup', 'popup': True}]})
        self.assertTrue(result['compatible'])
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertEqual(Project.model_validate({**project.model_dump(), **result['settings']}), project)
        self.assertEqual(result['canonical'], result['composed'])
        for text in ('设备 fault', 'Review code', '1. Stop safely.', '2. Inspect sensor.', 'fault recovery steps'):
            self.assertIn(text, result['canonical'])
        self.assertNotIn('Hidden popup', result['canonical'])
        self.assertNotIn('checked=""', result['canonical'])
        self.assertEqual(result['defaults']['update_ms'], 500)
        self.assertEqual(result['defaults']['historian'], {'tags': [], 'retention_days': 30, 'max_rows': 1000000})
        self.assertEqual(result['defaults']['languages'][0]['flag'], 'us')
        self.assertNotIn('theme', result['defaults'])
        for owner, paths in result['dependencies'].items():
            for name in ('project-settings.jsx', 'localization.jsx', 'runtime-api.mjs', 'api.mjs', 'security.jsx'):
                self.assertFalse(any(path.endswith('/' + name) for path in paths), (owner, name))
        self.assertEqual(set(result['dependencies']['metadata']), {'frontend/project-metadata.mjs', 'frontend/theme.mjs'})

    def test_empty_alarm_panel_and_complete_default_metadata_round_trip(self):
        project = Project(title='Empty', controls=[])
        result = frontend('project_metadata', project=project.model_dump(), catalog={'tags': [], 'screens': [], 'flags': ['us']})
        self.assertEqual(result['canonical'], result['composed'])
        self.assertIn('Add alarm', result['canonical'])
        self.assertEqual(Project.model_validate({**project.model_dump(), **result['settings']}), project)
