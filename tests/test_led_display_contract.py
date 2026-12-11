"""Actual LED/SDK output, compatibility identity and canonical read-only dependency graph."""
import unittest
from openhmi.project_models import LedDisplayControl, Project
from tests.test_frontend_contract import frontend


class LedDisplayContractTests(unittest.TestCase):
    def test_renderer_precision_overflow_quality_sdk_and_dependency_boundary(self):
        control = LedDisplayControl(kind='led_display', id='led', label='Reading', tag='Value', unit='C', digits=5, decimals=2)
        project = Project(title='LED', controls=[control], tags=[dict(name='Value', type='number', initial=0)],
            languages=[dict(code='zh', flag='cn', name='Chinese', translations={'control.led.label': '温度', 'control.led.unit': '摄氏度'})], default_language='zh')
        live = lambda value: dict(connected=True, values={'Value': value})
        cases = [dict(control=control.model_dump(), live=live(value)) for value in (0, -0.001, -12.34, 999.99, 1000, 1e21, '0012')]
        cases += [dict(control=control.model_dump(), live={**live(12.34), 'samples': {'Value': {'quality': 'stale'}}}),
                  dict(control=control.model_dump(), live={**live(12.34), 'connected': False})]
        cases.append(dict(control={**control.model_dump(), 'digits': 2, 'decimals': 0}, live=live(0)))
        result = frontend('led_display', project=project.model_dump(), cases=cases,
            invalid_cases=[dict(control={**control.model_dump(), **patch}, live=live(0)) for patch in ({'digits': 1}, {'decimals': 5})])
        self.assertTrue(result['compatible'])
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertEqual(result['canonical'], result['sdk'])
        for index, reading in ((0, '0.00'), (1, '0.00'), (2, '-12.34'), (3, '999.99')):
            with self.subTest(index=index):
                self.assertIn(f'aria-label="温度 {reading} 摄氏度"', result['canonical'][index])
                self.assertEqual(result['canonical'][index].count('<path '), 35)
                self.assertEqual(result['canonical'][index].count('<circle '), 1)
        for index, problem in ((4, 'DISPLAY OVERFLOW'), (5, 'DISPLAY OVERFLOW'), (6, 'BAD DATA'), (7, 'STALE'), (8, 'COMM LOSS')):
            with self.subTest(index=index):
                self.assertIn(problem, result['canonical'][index])
                self.assertNotIn('<svg', result['canonical'][index])
        self.assertEqual(result['canonical'][9].count('<path '), 14)
        self.assertNotIn('<circle', result['canonical'][9])
        for html in result['invalid']:
            self.assertIn('BAD RANGE', html); self.assertNotIn('<svg', html)
        for forbidden in ('edit-control.jsx', 'runtime-api.mjs', 'security.jsx'):
            self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies']), forbidden)
