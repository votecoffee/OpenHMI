"""Actual canvas surface/layout, compatibility exports and editor-free dependency graph."""
import unittest
from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class CanvasSurfaceContractTests(unittest.TestCase):
    def test_layers_members_locked_backgrounds_images_and_legacy_identity(self):
        image = 'a' * 64
        project = Project.model_validate(dict(title='Surface', controls=[dict(kind='label', id=id, label=label)
            for id, label in [('a', 'First'), ('b', 'Second'), ('c', 'Contained label')]], layout=dict(width=640, height=480,
            background=image, boxes={id: dict(x=10, y=20, width=100, height=40, z=index) for index, id in enumerate(('c', 'a', 'b'))},
            containers={'grid': dict(x=100, y=100, width=240, height=160, z=0, mode='grid', columns=1, members=['c'])},
            decorations={'background': dict(label='Background', x=0, y=0, width=600, height=400, z=100, kind='rectangle', fill='#aaaaaa', locked=True),
                'picture': dict(label='Machine', x=0, y=0, width=40, height=40, z=3, kind='image', image=image)}),
            languages=[dict(code='zh', name='Chinese', flag='cn', translations={'control.a.label': '设备A'})], default_language='zh'))
        result = frontend('canvas_surface', project=project.model_dump(), image=image)
        self.assertTrue(result['compatible']); self.assertTrue(result['ownLookup'])
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertEqual(result['canonical'], result['legacy'])
        self.assertEqual(result['top'], ['grid', 'a', 'b', 'picture']); self.assertEqual(result['members'], ['c'])
        self.assertEqual(result['imagePath'], '/api/canvas-images/' + image)
        self.assertEqual(result['imageNames'], ['背景', 'Image aaaaaaaa'])
        html = result['canonical']
        order = ['background', 'grid', 'a', 'b', 'picture']
        self.assertEqual(sorted(order, key=lambda id: html.index(f'data-canvas-object="{id}"')), order)
        self.assertIn('data-background-locked=""', html); self.assertIn('设备A', html)
        self.assertEqual(html.count('Contained label'), 1)
        self.assertNotIn('Select and move', html)
        for forbidden in ('canvas.jsx', 'image-picker.jsx', 'api.mjs', 'engineering.jsx', 'runtime-api.mjs'):
            self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies']), forbidden)
