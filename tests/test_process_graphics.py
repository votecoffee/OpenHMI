"""Render saved analog controls through the real live-quality/context boundary."""
from html.parser import HTMLParser
import json
import subprocess
import unittest

from pydantic import TypeAdapter

from openhmi.project_models import Control
from tests.test_frontend_contract import ROOT, frontend


class Markup(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.nodes = []
        self.text = []
        self.feed(html)

    def handle_starttag(self, tag, attrs): self.nodes.append((tag, dict(attrs)))
    def handle_data(self, data): self.text.append(data)
    def attributes(self, key): return [attrs for _, attrs in self.nodes if key in attrs]


class ProcessGraphicsTests(unittest.TestCase):
    def render(self, kind, lives):
        control = TypeAdapter(Control).validate_python({'id': 'level', 'kind': kind, 'tag': 'Level',
            'label': '液位 / Level', 'unit': '%', 'decimals': 2,
            'minimum': 0, 'maximum': 100, 'normal_low': 20, 'normal_high': 80}).model_dump(mode='json')
        result = frontend('process_graphics', cases=[{'control': control, 'live': live} for live in lives])
        self.assertEqual(result['compatibility'], dict(tank=True, gauge=True))
        return [Markup(html) for html in result['html']]

    def test_graphics_and_process_controls_do_not_import_chart_runtime(self):
        script = """import { build } from 'esbuild';
const results = await Promise.all(['process-graphics', 'process-controls'].map(name => build({
  entryPoints: ['frontend/' + name + '.jsx'], bundle: true, platform: 'node', format: 'esm',
  write: false, metafile: true, logLevel: 'silent', loader: { '.css': 'empty' } })));
console.log(JSON.stringify(results.map(result => Object.keys(result.metafile.inputs).filter(path => path.startsWith('frontend/')))));
"""
        result = subprocess.run(['node', '--input-type=module', '-e', script], cwd=ROOT,
            capture_output=True, text=True, timeout=60, check=True)
        graphics, controls = json.loads(result.stdout)
        self.assertEqual(set(graphics), {'frontend/process-graphics.jsx', 'frontend/process-graphics.css'})
        self.assertIn('frontend/process-graphics.jsx', controls)
        self.assertNotIn('frontend/charts.jsx', controls)
        self.assertNotIn('frontend/chart-fields.jsx', controls)

    def test_stale_bad_missing_and_disconnected_data_hide_live_geometry(self):
        lives = [
            {'connected': True, 'values': {'Level': 45}, 'samples': {'Level': {'quality': 'good'}}},
            {'connected': True, 'values': {'Level': 45}, 'samples': {'Level': {'quality': 'stale'}}},
            {'connected': True, 'values': {'Level': 45}, 'samples': {'Level': {'quality': 'bad'}}},
            {'connected': True, 'values': {}},
            {'connected': False, 'values': {'Level': 45}},
        ]
        for kind, marker in [('tank', 'data-tank-fill'), ('gauge', 'data-gauge-needle')]:
            with self.subTest(kind=kind):
                healthy, *invalid = self.render(kind, lives)
                self.assertEqual(len(healthy.attributes(marker)), 1)
                self.assertIn('45.00', ''.join(healthy.text))
                self.assertTrue(any(attrs.get('role') == 'img' and '液位 / Level' in attrs.get('aria-label', '') for _, attrs in healthy.nodes))
                for markup in invalid:
                    self.assertEqual(markup.attributes(marker), [])
                    self.assertEqual(len(markup.attributes('aria-haspopup')), 1)
                    self.assertNotIn('45.00', ''.join(markup.text))

    def test_out_of_scale_values_clamp_geometry_and_retain_actual_readout(self):
        lives = [{'connected': True, 'values': {'Level': value}} for value in (-20, 120)]
        low, high = self.render('tank', lives)
        self.assertEqual(low.attributes('data-tank-fill')[0]['style'], 'height:0%')
        self.assertEqual(high.attributes('data-tank-fill')[0]['style'], 'height:100%')
        for markup, text in [(low, '-20.00'), (high, '120.00')]:
            self.assertIn(text, ''.join(markup.text))
            self.assertIn('OUT OF SCALE', ''.join(markup.text))
        for markup in self.render('gauge', lives):
            needle = next(attrs for tag, attrs in markup.nodes if tag == 'line' and attrs.get('x1') == '80')
            self.assertAlmostEqual(float(needle['y2']), 102)
            self.assertIn('OUT OF SCALE', ''.join(markup.text))


if __name__ == '__main__': unittest.main()
