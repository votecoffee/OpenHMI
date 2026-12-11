"""Image runtime/authoring compatibility, strict saved properties and quality."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class ImageControlsContractTests(unittest.TestCase):
    def test_saved_images_fields_state_quality_and_motion_geometry(self):
        first, second = 'a' * 64, 'b' * 64
        project = Project.model_validate(dict(title='Images', controls=[
            dict(kind='image', id='picture', label='Machine', image=first, alt_text='Machine <设备>', fit='cover', show_label=False),
            dict(kind='state_image', id='valve', label='Valve', tag='Open', on_image=first, off_image=second,
                 on_text='Open', off_text='Closed', show_label=False),
            dict(kind='multi_state_image', id='state', label='Fixture', tag='Code', show_label=True,
                 states=[dict(value=0, label='Stopped', image=first), dict(value=3, label='Released', image=second)]),
            dict(kind='position_image', id='travel', label='Travel', tag='Position', image=first, unit='mm', decimals=2,
                 minimum=-10, maximum=10, direction='bottom_to_top', size_percent=30, show_label=True),
            dict(kind='rotation_image', id='angle', label='Rotation', tag='Position', image='', unit='deg', decimals=1,
                 minimum=-10, maximum=10, angle_start=-90, angle_end=90, size_percent=65, show_label=False),
        ], tags=[dict(name='Open', type='boolean', initial=False), dict(name='Code', type='integer', initial=0),
                 dict(name='Position', type='number', initial=0)],
            languages=[dict(code='en', name='English', flag='us', translations={'control.valve.off_text': '未运行'})]))
        live = dict(connected=True, values={'Open': False, 'Code': 0, 'Position': 0})
        cases = [dict(index=index, live=live) for index in range(5)]
        cases += [dict(index=1, live={**live, 'values': {**live['values'], 'Open': True}}),
                  dict(index=1, live={**live, 'samples': {'Open': {'quality': 'stale'}}})]
        cases += [dict(index=2, live={**live, 'values': {**live['values'], 'Code': value}}) for value in (99, 0.5)]
        cases += [dict(index=3, live={**live, 'values': {**live['values'], 'Position': 11}}),
                  dict(index=3, live=live, patch={'maximum': -10}),
                  dict(index=4, live={**live, 'samples': {'Position': {'quality': 'bad'}}}),
                  dict(index=0, live=live, patch={'image': ''}),
                  dict(index=1, live={**live, 'connected': False})]
        result = frontend('image_controls', project=project.model_dump(), cases=cases, image=first)
        self.assertTrue(result['compatible'])
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertEqual(result['canonical'], result['legacy'])
        for field in [*result['fields'], result['states']]: self.assertEqual(field['canonical'], field['legacy'])
        self.assertIn('disabled=""', result['fields'][1]['canonical'])
        self.assertIn('Current image', result['fields'][0]['canonical'])
        self.assertIn('State images', result['states']['canonical'])
        html = result['canonical']
        self.assertIn('alt="Machine &lt;设备&gt;"', html[0]); self.assertIn('object-fit:cover', html[0])
        self.assertNotIn('hmi-label', html[0]); self.assertIn('/api/canvas-images/' + second, html[1])
        self.assertIn('Valve: 未运行', html[1]); self.assertIn('Stopped', html[2])
        self.assertIn('--position:50%;--marker-size:30%', html[3])
        self.assertIn('--angle:0deg;--marker-scale:0.65', html[4]); self.assertIn('Rotation: 0.0 deg', html[4])
        self.assertIn('/api/canvas-images/' + first, html[5])
        self.assertIn('STALE DATA', html[6]); self.assertNotIn('<img', html[6])
        self.assertIn('Unknown state (99)', html[7]); self.assertNotIn('<img', html[7])
        self.assertIn('BAD DATA', html[8]); self.assertIn('OUT OF SCALE', html[9])
        self.assertNotIn('motion-marker', html[9]); self.assertIn('BAD RANGE', html[10])
        self.assertIn('BAD DATA', html[11]); self.assertNotIn('motion-marker', html[11])
        self.assertNotIn('<img', html[12]); self.assertIn('COMM LOSS', html[13])
        for name in ('state-image.jsx', 'image-fields.jsx', 'image-picker.jsx', 'api.mjs', 'image-api.mjs', 'runtime-api.mjs', 'security.jsx'):
            self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies']['runtime']), name)
        self.assertFalse(any(path.endswith('/image-controls.jsx') for path in result['dependencies']['fields']))
        self.assertTrue(any(path.endswith('/api.mjs') for path in result['dependencies']['fields']))
