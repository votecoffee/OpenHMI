"""Production trend editor, plot and sample calculations across module boundaries."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


def sample(epoch, value, quality='good'):
    return dict(epoch=epoch, value=value, quality=quality)


class TrendModulesContractTests(unittest.TestCase):
    def test_saved_pens_legacy_editor_plot_gaps_and_bundle_boundaries(self):
        project = Project.model_validate(dict(title='Trend', controls=[dict(kind='trend', id='process', label='设备',
            tags=['Value', 'Running'], seconds=60, series={'Value': dict(decimals=3, minimum=-20, maximum=80),
            'Running': dict(decimals=0)}, recording=dict(sample_ms=250, max_samples=128, start_tag='Start', stop_tag='Stop'))],
            tags=[dict(name='Value', type='number', initial=0), dict(name='Running', type='boolean', initial=False),
                  dict(name='Start', type='boolean', initial=False), dict(name='Stop', type='boolean', initial=False)]))
        analog = dict(tag='Value', binding='Value', digital=False, range=[0, 10], color='#002878',
                      samples=[sample(0, 0), sample(5, None, 'bad'), sample(10, 10)])
        digital = dict(tag='Running', binding='Running', digital=True, range=None, color='#11615b',
                       samples=[sample(0, False), sample(5, True), sample(10, False)])
        result = frontend('trend_modules', project=project.model_dump(), catalog={'tags': [
            {'name': 'Value', 'type': 'number'}, {'name': 'Running', 'type': 'boolean'},
            {'name': 'Other', 'type': 'number'}, {'name': 'Text', 'type': 'string'}]}, traces=[analog, digital],
            plot=dict(analog=[analog], digital=[digital], start=0, seconds=10, historical=True,
                      label='设备', cursor=0.5, pinned=True, hasHistory=True))
        self.assertTrue(result['compatible'])
        self.assertEqual(result['canonical'], result['legacy'])
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertIn('Boolean lane', result['canonical'])
        self.assertIn('Other (number)', result['canonical'])
        self.assertNotIn('Text (string)', result['canonical'])
        self.assertIn('Value minimum', result['canonical'])
        self.assertEqual(result['traces'][0].count('<circle'), 2)
        self.assertNotIn('<polyline', result['traces'][0])
        self.assertIn('points="0,23 300,23 300,5 600,5 600,23"', result['traces'][1])
        self.assertIn('data-trend-lane="Running"', result['plot'])
        self.assertEqual(result['plot'].count('data-trend-cursor='), 2)
        for owner, paths in result['dependencies'].items():
            for forbidden in ('trend.jsx', 'trend-recording.jsx', 'history-api.mjs', 'runtime-api.mjs', 'controls.jsx'):
                self.assertFalse(any(path.endswith('/' + forbidden) for path in paths), (owner, forbidden))
        self.assertEqual(result['dependencies']['samples'], ['frontend/trend-samples.mjs'])

    def test_sample_quality_extreme_scaling_heartbeat_gaps_and_cursor_values(self):
        rows = [sample(0, 0), sample(10, 10), sample(20, None, 'bad'), sample(30, 30)]
        held = dict(samples=[sample(110, 2), sample(140, None, 'bad')],
                    context=dict(previous=sample(90, 1), hold_seconds=20), start=100, end=150)
        result = frontend('trend_samples', scales=[
            dict(settings={}, samples=[sample(0, 0), sample(1, 10), sample(2, 100, 'bad'), sample(3, True)]),
            dict(settings={'minimum': 0, 'maximum': 0}, samples=[]),
            dict(settings={'maximum': 100}, samples=[]),
            dict(settings={'minimum': -1, 'maximum': 1}, samples=[]),
            dict(settings={}, samples=[sample(0, 1, 'stale')]),
        ], positions=[dict(value=value, range=[-1e308, 1e308]) for value in (-1e308, 0, 1e308)] + [dict(value=5, range=[5, 5])],
            good=[dict(row=sample(0, False), digital=True), dict(row=sample(0, False), digital=False),
                  dict(row=sample(0, 0, 'stale'), digital=False), dict(row=sample(0, 0), digital=False)],
            holds=[held], cursors=[dict(series=dict(samples=rows, digital=False), epoch=epoch) for epoch in (5, 15, 20, 25, 30, 31)] + [
                dict(series=dict(samples=[sample(0, False), sample(10, True)], digital=True), epoch=5)])
        self.assertEqual(result['scales'], [[0, 10], None, None, [-1, 1], None])
        self.assertEqual(result['positions'], [160, 80, 0, 80])
        self.assertEqual(result['good'], [True, False, False, True])
        self.assertEqual(result['holds'], [[sample(100, 1), sample(110, 1), sample(110, 2), sample(130, 2),
                                            {'epoch': 130, 'quality': 'stale'}, sample(140, None, 'bad')]])
        self.assertEqual(result['cursors'], [5, None, None, None, 30, None, False])
