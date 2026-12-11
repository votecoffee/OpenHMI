"""Actual Python/HTTP replies through browser guards and static production renderers."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests import test_source_reconciliation as fixtures
from tests.test_frontend_contract import frontend
from openhmi.source_transfer import MAX_SOURCE_REQUEST


class SourcePreviewContractTests(unittest.TestCase):
    fixture = fixtures.SourceReconciliationTests.fixture

    def test_http_shape_identity_request_bounds_and_static_renderer(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        app, client, _, body, _, _ = self.fixture(root)
        actual = client.post('/api/project/source/preview', json=body).json()
        replies = [actual]
        for field, value in [('project_instance', 'f' * 32), ('project_id', 'f' * 32),
                             ('draft_revision', body['expected_revision'] + 1), ('candidate_project', None),
                             ('candidate_hash', 'bad'), ('diagnostics', [{}])]:
            changed = deepcopy(actual); changed[field] = value; replies.append(changed)
        false = deepcopy(actual); false.update(ready=False, candidate_project=None, candidate_hash=None)
        replies.append(false)
        context = app.state.store.snapshot() | {'project_instance': app.state.project_instance}
        rendered = frontend('source_preview', request=body, context=context, replies=replies,
            texts=[json.dumps(body), '{invalid', json.dumps({**body, 'expected_revision': 9007199254740993})],
            project=actual['candidate_project'], catalog=client.get('/api/catalog').json(),
            live={'project': actual['candidate_project'], 'connected': True, 'values': {'Dose': 12.5}})
        self.assertEqual(rendered['checks'], [True] + [False] * 6 + [True])
        self.assertIn('request', rendered['parsed'][0])
        self.assertTrue(all('error' in result for result in rendered['parsed'][1:]))
        self.assertEqual(rendered['maxRequestBytes'], MAX_SOURCE_REQUEST)
        self.assertIn('Reviewed source 剂量', rendered['html'])
        self.assertIn('12.5', rendered['html'])

    def test_cached_scalar_udt_and_connection_values_require_unchanged_binding(self):
        project = dict(tags=[dict(name='Program:Main.Machine', type='struct', connection='plc', address='Machine',
                                  members={'Value': 'number', 'Nested.Ready': 'boolean'})],
                       connections=[dict(id='plc', path='192.0.2.1', enabled=True)])
        live = dict(project=project, connected=True, values={'Program:Main.Machine.Value': 12.5,
                    'Program:Main.Machine.Nested.Ready': True, 'TankLevel': 42},
                    samples={}, connections=[dict(id='plc', connected=True)])
        changed = deepcopy(project); changed['tags'][0]['address'] = 'OtherMachine'
        route = deepcopy(project); route['connections'][0]['path'] = '192.0.2.2'
        project['alarms'] = []
        changed['alarms'] = []
        route['alarms'] = [dict(id='new_alarm', tag='TankLevel')]
        live['alarms'] = {'active_count': 2}
        live['alarmConnected'] = True
        result = frontend('source_preview', cacheCases=[dict(live=live, candidate=item) for item in [project, changed, route]])['cached']
        self.assertEqual(result[0]['values'], live['values'])
        for item in result[1:]:
            self.assertEqual(item['values'], {'TankLevel': 42})
            self.assertEqual(item['samples']['Program:Main.Machine.Value']['quality'], 'pending')
            self.assertIsNone(item['activeRevision'])
        self.assertFalse(result[2]['connections'][0]['connected'])
        self.assertIsNone(result[2]['alarms'])
        self.assertFalse(result[2]['alarmConnected'])
