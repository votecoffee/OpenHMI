"""Canonical time renderer/UTC helpers, legacy identity and read-only bundle boundary."""
import unittest

from openhmi.edit_limits import MAX_UTC_EPOCH
from openhmi.project_models import Project, DateTimeDisplayControl, DurationDisplayControl
from tests.test_frontend_contract import frontend


class TimeDisplayContractTests(unittest.TestCase):
    def test_utc_helpers_rendering_quality_and_no_edit_dependency(self):
        clock = DateTimeDisplayControl(kind='date_time_display', id='clock', label='Clock', tag='Epoch')
        elapsed = DurationDisplayControl(kind='duration', id='elapsed', label='Elapsed', tag='Elapsed', decimals=3)
        seconds = elapsed.model_copy(update={'source_unit': 'seconds'})
        project = Project(title='Time', controls=[clock, elapsed], tags=[dict(name='Epoch', type='number', initial=0),
            dict(name='Elapsed', type='number', initial=0)], languages=[dict(code='zh', flag='cn', name='Chinese',
            translations={'control.clock.label': '时钟'})], default_language='zh')
        good = dict(connected=True, values={'Epoch': 0, 'Elapsed': 90061001})
        stale = {**good, 'samples': {'Epoch': {'quality': 'stale'}}}
        cases = [dict(control=clock.model_dump(), live=live) for live in [good, {**good, 'values': {'Epoch': MAX_UTC_EPOCH}},
            {**good, 'values': {'Epoch': MAX_UTC_EPOCH + 1}}, stale, {**good, 'connected': False}, {**good, 'values': {'Epoch': '0012'}}]]
        cases += [dict(control=control.model_dump(), live={**good, 'values': {'Elapsed': value}}) for control, value in
            [(elapsed, 90061001), (seconds, 59.9996), (elapsed, 0), (elapsed, -1), (seconds, 1e20)]]
        result = frontend('time_display', project=project.model_dump(), cases=cases,
            epochs=[0, MAX_UTC_EPOCH, -1, MAX_UTC_EPOCH + 1, .5, '0012'],
            fields=['1970-01-01T00:00:00', '9999-12-31T23:59:59', '', 'garbage'])
        self.assertTrue(result['compatible']); self.assertEqual(result['maximum'], MAX_UTC_EPOCH)
        self.assertEqual([row['valid'] for row in result['epochs']], [True, True, False, False, False, False])
        self.assertEqual(result['fields'], [0, MAX_UTC_EPOCH, None, None])
        self.assertEqual(result['epochs'][0]['display'], '1970-01-01 00:00:00 UTC')
        self.assertEqual(result['epochs'][1]['field'], '9999-12-31T23:59:59')
        self.assertEqual(Project.model_validate(result['project']), project)
        for index, reading in [(0, '1970-01-01 00:00:00 UTC'), (1, '9999-12-31 23:59:59 UTC'),
                (2, 'Invalid UTC timestamp'), (3, 'STALE'), (4, 'COMM'), (5, 'BAD'), (6, '25:01:01.001'),
                (7, '00:01:00.000'), (8, '00:00:00.000'), (9, 'Invalid duration'), (10, 'Invalid duration')]:
            with self.subTest(index=index): self.assertIn(reading, result['html'][index])
        self.assertIn('时钟', result['html'][0])
        self.assertNotIn('1970-01-01', result['html'][3])
        self.assertNotIn('1970-01-01', result['html'][4])
        for forbidden in ('edit-control.jsx', 'runtime-api.mjs', 'security.jsx'):
            self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies']), forbidden)
