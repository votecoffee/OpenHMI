"""Focused engineering panels retain saved fields and dispatcher rendering."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class EngineeringPanelsContractTests(unittest.TestCase):
    def test_nondefault_saved_metadata_composition_and_dependencies(self):
        members = {name: 'integer' for name in ('RequestSequence', 'AcceptedSequence', 'CompletedSequence', 'ResultCode')}
        members['Permit'] = 'boolean'
        project = Project.model_validate(dict(title='Panels', controls=[], update_ms=333,
            connections=[dict(id='offline', name='设备 PLC', path='offline-only/0', enabled=False,
                              timeout_seconds=1.3, program_tags=False)],
            tags=[dict(name='Count', type='integer', initial=0), dict(name='Cmd', type='struct', writable=True,
                       members=members, initial={name: False if kind == 'boolean' else 0 for name, kind in members.items()})],
            screens=[dict(id='details', title='设备 details', update_ms=750, popup=True)],
            faceplates=[dict(id='unit', name='Unit 设备', udt_type='UnitType', members={'Count': 'integer'})],
            commands=[dict(id='cycle', name='Cycle 设备', root_tag='Cmd', permit_member='Permit',
                           timeout_seconds=1.5, update_ms=500, security_groups=['Operators'])],
            historian=dict(retention_days=7, max_rows=1000,
                           tags=[dict(tag='Count', sample_ms=250, deadband=0, mode='change')])))
        result = frontend('engineering_panels', project=project.model_dump())
        self.assertEqual(Project.model_validate(result['project']), project)
        expected = {'commands': 'Cycle 设备', 'screens': '设备 details', 'connections': '设备 PLC',
                    'faceplates': 'UnitType', 'history': 'Count logging mode'}
        for tab, text in expected.items():
            with self.subTest(tab=tab):
                self.assertEqual(result['panels'][tab]['canonical'], result['panels'][tab]['composed'])
                self.assertIn(text, result['panels'][tab]['canonical'])
                paths = result['dependencies'][tab]
                forbidden = ['engineering.jsx', 'tag-manager.jsx', 'canvas.jsx', 'runtime-api.mjs']
                if tab != 'connections': forbidden.append('engineering-api.mjs')
                if tab != 'history': forbidden.append('history-export.jsx')
                for name in forbidden:
                    self.assertFalse(any(path.endswith('/' + name) for path in paths), name)

    def test_empty_settings_have_matching_initial_forms(self):
        result = frontend('engineering_panels', project=Project(title='Empty', controls=[]).model_dump())
        for panel in result['panels'].values():
            self.assertEqual(panel['canonical'], panel['composed'])
        self.assertIn('Add history tags and apply the draft', result['panels']['history']['canonical'])
