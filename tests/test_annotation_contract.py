"""Canonical annotation ownership, real saved schemas, escaping and dependency boundary."""
from typing import get_args
import unittest
from openhmi.project_models import Project, LabelControl, SymbolControl
from tests.test_frontend_contract import frontend


class AnnotationContractTests(unittest.TestCase):
    def test_catalog_styles_localization_compatibility_and_no_live_dependency(self):
        controls = [LabelControl(kind='label', id='note', label='Machine', font_size=72, alignment='end', weight='bold')]
        shapes = get_args(SymbolControl.model_fields['symbol'].annotation)
        for index, shape in enumerate(shapes):
            controls.append(SymbolControl(kind='symbol', id=f'shape{index}', label='Direction', symbol=shape,
                size=96, rotation=(index % 4) * 90))
        project = Project(title='Annotations', controls=controls, languages=[dict(code='zh', flag='cn', name='Chinese',
            translations={'control.note.label': '设备 <script>alert(1)</script>', 'control.shape0.label': '出口 <&>'})], default_language='zh')
        result = frontend('annotations', project=project.model_dump())
        self.assertTrue(result['compatible']); self.assertEqual(result['symbolKeys'], list(shapes))
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertEqual(result['canonical'], result['legacy'])
        label = result['canonical'][0]
        self.assertIn('font-size:72px;text-align:end;font-weight:bold', label)
        self.assertIn('设备 &lt;script&gt;alert(1)&lt;/script&gt;', label); self.assertNotIn('<script>', label)
        self.assertIn('aria-label="出口 &lt;&amp;&gt;"', result['canonical'][1])
        for index, html in enumerate(result['canonical'][1:]):
            self.assertIn(f'transform="rotate({index % 4 * 90} 12 12)"', html)
            self.assertIn('width="96" height="96"', html)
            self.assertEqual(html.count('<path '), 1)
        for control in result['project']['controls']: self.assertNotIn('tag', control)
        for forbidden in ('live-quality.jsx', 'edit-control.jsx', 'runtime-api.mjs', 'security.jsx'):
            self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies']), forbidden)
