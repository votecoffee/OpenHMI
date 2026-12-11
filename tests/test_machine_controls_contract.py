"""Saved machine controls, quality, compatibility exports and write isolation."""
from typing import get_args
import unittest

from openhmi.project_models import Project
from openhmi.control_models_base import MachineState
from tests.test_frontend_contract import frontend


class MachineControlsContractTests(unittest.TestCase):
    def test_rendering_saved_fields_quality_and_independent_dependencies(self):
        states = [dict(value=0, label='Manual', symbol='square', color='#555555'),
                  dict(value=1, label='Auto 设备', symbol='diamond', color='#333333')]
        project = Project.model_validate(dict(title='Machine', controls=[
            dict(kind='multi_state', id='state', label='Machine state', tag='Feedback', states=states),
            dict(kind='bitfield', id='bits', label='Status word', tag='Word', bits=[dict(bit=0, label='Low'), dict(bit=31, label='High 设备')]),
            dict(kind='stack_light', id='lamps', label='Signals', orientation='horizontal', lamps=[
                dict(tag='Running', label='Running', active_when=True, color='#36744b'),
                dict(tag='Fault', label='Healthy', active_when=False, color='#b3272a')]),
            dict(kind='permissives', id='checks', label='Checks', checks=[
                dict(tag='Running', label='Motor ready', expected=True), dict(tag='Fault', label='No fault', expected=False)]),
            dict(kind='mode_selector', id='mode', label='Operating mode', tag='Request', confirmed_tag='Feedback',
                 states=states, presentation='segments', security_groups=['Operators'], enabled_tag='Permit'),
        ], tags=[dict(name=name, type=kind, initial=value, writable=name == 'Request') for name, kind, value in (
            ('Request', 'integer', 0), ('Feedback', 'integer', 1), ('Word', 'integer', -2147483647),
            ('Running', 'boolean', True), ('Fault', 'boolean', False), ('Permit', 'boolean', True))],
            languages=[dict(code='en', name='English', flag='us', translations={'control.state.label': '设备状态'})]))
        live = dict(connected=True, activeRevision=7, values={item.name: item.initial for item in project.tags})
        session = dict(configured=True, user=dict(name='Operator', permissions=['runtime.write'], groups=['Operators']), groups=[])
        cases = [dict(index=index, live=live, session=session) for index in range(5)]
        bad = {**live, 'samples': {'Fault': {'quality': 'bad'}, 'Feedback': {'quality': 'stale'}}}
        cases += [dict(index=index, live=bad, session=session) for index in (2, 3, 4)]
        cases += [dict(index=0, live={**live, 'values': {**live['values'], 'Feedback': value}}, session=session) for value in (1.5, 99)]
        cases += [dict(index=1, live={**live, 'values': {**live['values'], 'Word': 2 ** 32}}, session=session),
                  dict(index=4, live=live), dict(index=0, live={**live, 'connected': False})]
        controls = project.model_dump()['controls']
        result = frontend('machine_controls', project=project.model_dump(), cases=cases,
            fields=dict(StateFields=states, BitfieldFields=controls[1]['bits'], StackLightFields=controls[2]['lamps'],
                        PermissiveFields=controls[3]['checks']), catalog={'tags': [
                {'name': 'Running', 'type': 'boolean'}, {'name': 'Fault', 'type': 'boolean'}, {'name': 'Word', 'type': 'number'}]})
        self.assertTrue(result['compatible'])
        self.assertEqual(result['canonical'], result['legacy'])
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertEqual(set(result['symbolKeys']), set(get_args(MachineState.model_fields['symbol'].annotation)))
        for editor in result['editors']: self.assertEqual(editor['canonical'], editor['legacy'])
        html = result['canonical']
        self.assertIn('设备状态', html[0]); self.assertIn('Auto 设备', html[0])
        self.assertIn('0x80000001', html[1]); self.assertIn('data-bit="31"', html[1])
        self.assertEqual(html[2].count('data-lamp-state="on"'), 2)
        self.assertEqual(html[3].count('✓ Ready'), 2)
        self.assertIn('Waiting for PLC confirmation', html[4])
        self.assertIn('data-lamp-state="on"', html[5]); self.assertIn('data-lamp-state="unavailable"', html[5])
        self.assertIn('BAD DATA', html[5]); self.assertIn('✓ Ready', html[6]); self.assertIn('BAD DATA', html[6])
        self.assertIn('STALE DATA', html[7]); self.assertIn('disabled=""', html[7])
        self.assertIn('BAD DATA', html[8]); self.assertIn('Unknown state (99)', html[9])
        self.assertIn('Outside 32-bit range', html[10]); self.assertIn('Locked: Operating mode', html[11])
        self.assertIn('COMM LOSS', html[12])
        for owner in ('fields', 'readouts'):
            for forbidden in ('runtime-api.mjs', 'security.jsx', 'machine-state.jsx', 'mode-selector.jsx'):
                self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies'][owner]), (owner, forbidden))
        self.assertFalse(any(path.endswith('/machine-fields.jsx') for path in result['dependencies']['readouts']))
        self.assertFalse(any(path.endswith('/live-quality.jsx') for path in result['dependencies']['fields']))
        self.assertTrue(any(path.endswith('/runtime-api.mjs') for path in result['dependencies']['mode']))
