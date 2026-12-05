"""Actual Puck chart-field edits through saved-control models and serializers."""
import json
import subprocess
import unittest

from pydantic import TypeAdapter, ValidationError

from openhmi.project_models import Control
from tests.test_frontend_contract import ROOT, frontend


CONTROL = TypeAdapter(Control)
CATALOG = {'tags': [
    {'name': name, 'type': 'number', 'writable': False} for name in
    ['TankLevel', 'RecipeRevision', 'AlarmWord', *[f'Value{i}' for i in range(12)]]
] + [{'name': 'NotNumeric', 'type': 'boolean', 'writable': False}],
    'actions': [], 'security_groups': [], 'faceplates': [], 'commands': [], 'screens': [], 'connections': []}


class ChartFieldsContractTests(unittest.TestCase):
    def test_editor_module_does_not_import_runtime_or_localization(self):
        script = """import { build } from 'esbuild';
const result = await build({ entryPoints: ['frontend/chart-fields.jsx'], bundle: true,
  platform: 'node', format: 'esm', write: false, metafile: true, logLevel: 'silent' });
console.log(JSON.stringify(Object.keys(result.metafile.inputs).filter(path => path.startsWith('frontend/'))));
"""
        result = subprocess.run(['node', '--input-type=module', '-e', script], cwd=ROOT,
            capture_output=True, text=True, timeout=60, check=True)
        self.assertEqual(json.loads(result.stdout), ['frontend/chart-fields.jsx'])

    def edit(self, component, actions=(), **kwargs):
        result = frontend('chart_fields', component=component, actions=actions, catalog=CATALOG, **kwargs)
        self.assertTrue(result['inputUnchanged'])
        self.assertEqual(result['compatibility'], dict(fields=True, xy=True, defaults=True, palette=True))
        return result['states']

    def assert_roundtrip(self, controls):
        # Validate callbacks' actual output, then ensure no stored field is lost.
        expected = [CONTROL.validate_python(control).model_dump(mode='json') for control in controls]
        projects = [{'title': 'Chart contract', 'columns': 2, 'controls': [control]} for control in expected]
        actual = frontend('roundtrip', projects=projects)
        self.assertEqual([project['controls'][0] for project in actual], expected)

    def test_all_chart_editor_bindings_and_limits_match_saved_models(self):
        for component, noun, minimum, maximum in [('BarGraph', 'bar', 1, 12),
                ('RadarChart', 'axis', 3, 8), ('PieChart', 'slice', 2, 8), ('XYChart', 'point', 1, 8)]:
            with self.subTest(component=component):
                states = self.edit(component, [{'button': f'Add {noun}'}] * (maximum - minimum)
                    + [{'button': f'Remove {noun}'}] * (maximum - minimum))
                self.assertTrue(all(button['disabled'] for button in states[0]['buttons'] if button['label'] == f'Remove {noun}'))
                self.assertTrue(next(button['disabled'] for button in states[maximum - minimum]['buttons'] if button['label'] == f'Add {noun}'))
                self.assertEqual(len(states[-1]['control']['series']), minimum)
                self.assert_roundtrip([state['control'] for state in states])
                for length in (minimum - 1, maximum + 1):
                    invalid = {**states[0]['control'], 'series': [states[0]['control']['series'][0]] * length}
                    with self.assertRaises(ValidationError) as error: CONTROL.validate_python(invalid)
                    self.assertIn('too_short' if length < minimum else 'too_long',
                                  {item['type'] for item in error.exception.errors()})

    def test_radar_edits_precision_units_and_invalid_empty_range(self):
        states = self.edit('RadarChart', [
            {'field': 'Series label', 'row': 1, 'value': '压力 / Pressure'},
            {'field': 'Decimal places', 'row': 1, 'value': '4'},
            {'field': 'Units', 'row': 1, 'value': 'kPa'},
            {'field': 'Axis minimum', 'row': 1, 'value': -25},
            {'field': 'Axis maximum', 'row': 1, 'value': 250},
            {'field': 'Axis maximum', 'row': 1, 'value': None},
        ])
        row = states[-2]['control']['series'][1]
        self.assertEqual({key: row[key] for key in ('label', 'decimals', 'unit', 'minimum', 'maximum')},
            dict(label='压力 / Pressure', decimals=4, unit='kPa', minimum=-25, maximum=250))
        self.assert_roundtrip([state['control'] for state in states[:-1]])
        self.assertIsNone(states[-1]['control']['series'][1]['maximum'])
        with self.assertRaises(ValidationError): CONTROL.validate_python(states[-1]['control'])

    def test_pie_filter_and_unavailable_tag_preserve_binding(self):
        states = self.edit('PieChart', [{'field': 'Tag', 'row': 0, 'value': 'AlarmWord'}])
        self.assertNotIn('AlarmWord', states[-1]['selects'][2])
        self.assertNotIn('NotNumeric', states[-1]['selects'][0])
        self.assert_roundtrip([state['control'] for state in states])
        missing = self.edit('BarGraph', series=[{'tag': 'RetiredTag', 'label': 'Retained', 'decimals': 2}])
        self.assertIn('RetiredTag', missing[0]['selects'][0])
        self.assertEqual(missing[0]['control']['series'][0]['tag'], 'RetiredTag')

    def test_xy_callbacks_preserve_independent_tags_and_unicode_labels(self):
        states = self.edit('XYChart', [
            {'button': 'Add point'}, {'field': 'X tag', 'row': 1, 'value': 'Value1'},
            {'field': 'Y tag', 'row': 1, 'value': 'Value2'},
            {'field': 'Series label', 'row': 1, 'value': '回流'},
            {'button': 'Remove point', 'row': 0},
        ])
        self.assertEqual(states[-1]['control']['series'], [{'x_tag': 'Value1', 'y_tag': 'Value2', 'label': '回流'}])
        self.assertNotIn('NotNumeric', states[-1]['selects'][0])
        self.assert_roundtrip([state['control'] for state in states])


if __name__ == '__main__': unittest.main()
