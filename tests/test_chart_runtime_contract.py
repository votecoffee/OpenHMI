"""Saved runtime chart families, legacy exports, per-binding quality and scaling."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class ChartRuntimeContractTests(unittest.TestCase):
    def test_saved_axes_quality_ranges_pie_totals_and_module_boundaries(self):
        series = [dict(tag='A', label='A 设备', decimals=2), dict(tag='B', label='B', decimals=1)]
        project = Project.model_validate(dict(title='Charts', controls=[
            dict(kind='pie', id='pie', label='Mixture', unit='kg', series=series),
            dict(kind='xy', id='xy', label='Position', decimals=3, x_minimum=0, x_maximum=100,
                 y_minimum=0, y_maximum=200, x_unit='mm', y_unit='N', series=[
                     dict(x_tag='A', y_tag='B', label='Part 设备'), dict(x_tag='B', y_tag='C', label='Other')]),
            dict(kind='bar', id='bar', label='Deviation', unit='mm', minimum=-100, maximum=100, series=series),
            dict(kind='radar', id='radar', label='Profile', series=[
                dict(tag=tag, label=tag, decimals=2, unit='%', minimum=0, maximum=high)
                for tag, high in [('A', 100), ('B', 200), ('C', 100)]]),
        ], tags=[dict(name=name, type='number', initial=value) for name, value in [('A', 25), ('B', 75), ('C', 50)]],
            languages=[dict(code='en', name='English', flag='us', translations={'control.pie.label': '配比'})]))
        live = dict(connected=True, values={'A': 25, 'B': 75, 'C': 50})
        mixed = {**live, 'samples': {'A': {'quality': 'stale'}}}
        cases = [dict(index=index, live=live) for index in range(4)]
        cases += [dict(index=index, live=mixed) for index in range(4)]
        for a, b in [(0, 0), (-1, 2), (1e308, 1e308)]:
            cases.append(dict(index=0, live={**live, 'values': {**live['values'], 'A': a, 'B': b}}))
        cases += [dict(index=1, live={**live, 'values': {**live['values'], 'A': -1}}),
                  dict(index=1, live=live, patch={'x_maximum': 0}),
                  dict(index=2, live=live, patch={'maximum': -100}),
                  dict(index=2, live={**live, 'values': {**live['values'], 'A': -50}})]
        result = frontend('chart_runtime', project=project.model_dump(), cases=cases)
        self.assertTrue(result['compatible'])
        self.assertEqual(result['canonical'], result['legacy'])
        self.assertEqual(Project.model_validate(result['project']), project)
        html = result['canonical']
        self.assertIn('配比', html[0]); self.assertIn('A 设备', html[0])
        self.assertIn('25.0%', html[0]); self.assertIn('75.0%', html[0])
        self.assertIn('data-xy-point="1"', html[1]); self.assertIn('Part 设备', html[1])
        self.assertEqual(html[2].count('data-bar-fill='), 2)
        self.assertIn('data-radar-profile=', html[3])
        for index in (4, 5, 6, 7): self.assertIn('STALE DATA', html[index])
        self.assertNotIn('data-pie-slice=', html[4]); self.assertIn('75.0', html[4])
        self.assertNotIn('data-xy-point="1"', html[5]); self.assertIn('data-xy-point="2"', html[5])
        self.assertEqual(html[6].count('data-bar-fill='), 1)
        self.assertNotIn('data-radar-profile=', html[7]); self.assertEqual(html[7].count('class="radar-dot"'), 2)
        self.assertIn('All slice values are zero', html[8]); self.assertNotIn('data-pie-slice=', html[8])
        self.assertIn('Negative slice value', html[9]); self.assertNotIn('data-pie-slice=', html[9])
        self.assertEqual(html[10].count('50.0%'), 2); self.assertNotIn('NaN', html[10]); self.assertNotIn('Infinity', html[10])
        self.assertIn('OUT OF SCALE', html[11]); self.assertNotIn('data-xy-point="1"', html[11])
        self.assertIn('data-xy-point="2"', html[11])
        self.assertIn('BAD RANGE', html[12]); self.assertNotIn('class="xy-plot"', html[12])
        self.assertIn('BAD RANGE', html[13]); self.assertNotIn('data-bar-fill=', html[13])
        self.assertIn('left:25%;width:25%', html[14])
        for owner, paths in result['dependencies'].items():
            forbidden = ['charts.jsx', 'chart-fields.jsx', 'palette-process.jsx', 'runtime-api.mjs', 'security.jsx']
            forbidden += [name + '-chart.jsx' for name in ('pie', 'xy', 'process') if name != owner]
            for name in forbidden:
                self.assertFalse(any(path.endswith('/' + name) for path in paths), (owner, name))
        self.assertEqual(result['dependencies']['values'], ['frontend/chart-values.mjs'])
