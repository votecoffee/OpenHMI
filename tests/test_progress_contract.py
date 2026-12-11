"""Progress renderer ownership, real saved contract, bounds/quality and dependency graph."""
import unittest
from openhmi.project_models import Project, ProgressControl
from tests.test_frontend_contract import frontend


class ProgressContractTests(unittest.TestCase):
    def test_normalized_reading_clipping_quality_and_no_write_dependency(self):
        control = ProgressControl(kind='progress', id='travel', label='Travel', tag='Value', unit='mm', decimals=2, minimum=0, maximum=4)
        project = Project(title='Progress', controls=[control], tags=[dict(name='Value', type='number', initial=0)],
            languages=[dict(code='zh', flag='cn', name='Chinese', translations={'control.travel.label': '行程', 'control.travel.unit': '毫米'})], default_language='zh')
        live = lambda value: dict(connected=True, values={'Value': value})
        cases = [dict(control=control.model_dump(), live=live(value)) for value in (0, 2, 5, -1, '0012')]
        cases += [dict(control=control.model_dump(), live={**live(2), 'samples': {'Value': {'quality': 'stale'}}}),
            dict(control=control.model_dump(), live={**live(2), 'connected': False}),
            dict(control={**control.model_dump(), 'maximum': 0}, live=live(2))]
        result = frontend('progress', project=project.model_dump(), cases=cases)
        self.assertTrue(result['compatible']); self.assertEqual(result['canonical'], result['legacy'])
        self.assertEqual(Project.model_validate(result['project']), project)
        for index, normalized in ((0, '0'), (1, '0.5'), (2, '1'), (3, '0')):
            with self.subTest(index=index):
                self.assertIn(f'max="1" value="{normalized}"', result['canonical'][index])
                self.assertIn('aria-label="行程"', result['canonical'][index])
        self.assertIn('aria-valuetext="2.00 毫米"', result['canonical'][1])
        for index in (2, 3): self.assertIn('OUT OF SCALE', result['canonical'][index])
        for index, problem in ((4, 'BAD DATA'), (5, 'STALE'), (6, 'COMM LOSS'), (7, 'BAD RANGE')):
            self.assertIn(problem, result['canonical'][index]); self.assertNotIn('<progress', result['canonical'][index])
        for forbidden in ('display-controls.jsx', 'edit-control.jsx', 'runtime-api.mjs', 'security.jsx', 'controls.jsx', 'palette-process.jsx'):
            self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies']), forbidden)
