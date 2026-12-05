"""Actual HTTP identity headers through the production opt-in runtime reader."""
import json
import unittest
from unittest.mock import Mock

from fastapi.testclient import TestClient
from openhmi.server import create_app
from tests.test_frontend_contract import frontend


class BrowserProjectIdentityTests(unittest.TestCase):
    def fixture(self):
        app = create_app(hold_connections=True)
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory = Mock(side_effect=AssertionError('Offline test cannot contact a PLC'))
        client = TestClient(app)  # No background acquisition/lifespan required.
        self.addCleanup(client.close)
        return app, client

    def wire(self, response):
        return dict(status=response.status_code, headers=dict(response.headers), body=response.text)

    def test_real_same_project_reads_accept_but_other_project_data_never_rebinds_or_retries(self):
        original, client = self.fixture()
        replacement, other = self.fixture()
        paths = ['/api/tags', '/api/tags?status_only=true', '/api/alarms', '/api/recipes/selected', '/api/security/session', '/api/catalog']
        initial = self.wire(client.get('/api/project'))
        same, foreign = [self.wire(client.get(path)) for path in paths], [self.wire(other.get(path)) for path in paths]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        stale = other.post('/api/controls/toggle/activate', json={}, headers={'X-OpenHMI-Project': original.state.project_instance})
        self.assertEqual(stale.status_code, 409)
        result = frontend('http_context', requests=[dict(path='/api/project')] + [dict(path=path, runtime=True) for path in paths * 2]
                          + [dict(path='/api/controls/toggle/activate', options={'method': 'POST'})],
                          replies=[initial, *same, *foreign, self.wire(stale)])
        self.assertTrue(all('data' in row for row in result['results'][1:7]))
        self.assertTrue(all(row.get('project_context') and row['project_changed'] and 'data' not in row for row in result['results'][7:13]))
        self.assertTrue(result['results'][-1]['conflict'])
        self.assertEqual(len(result['calls']), 14)
        for call in result['calls'][1:]:
            self.assertEqual(call['headers']['X-OpenHMI-Project'], original.state.project_instance)
            self.assertNotIn('unexpected_project_read_option', call)
        self.assertEqual(replacement.state.activity.query()['items'], [])
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_missing_malformed_headers_reject_before_json_and_matching_source_recovers(self):
        app, client = self.fixture()
        initial = self.wire(client.get('/api/project'))
        good = self.wire(client.get('/api/tags'))
        replies = []
        for source in (None, '', 'short', 'F' * 32, 'f' * 32):
            headers = {key: value for key, value in good['headers'].items() if key != 'x-openhmi-project'}
            if source is not None: headers['x-openhmi-project'] = source
            replies.append(dict(status=200, headers=headers, body='not JSON; identity must be checked first'))
        result = frontend('http_context', requests=[dict(path='/api/project')] + [dict(path='/api/tags', runtime=True) for _ in replies + [good]],
                          replies=[initial, *replies, good])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][1:-1]))
        self.assertEqual([row['project_changed'] for row in result['results'][1:-1]], [False] * 4 + [True])
        self.assertEqual(result['results'][-1]['data'], json.loads(good['body']))
        self.assertEqual(len(result['calls']), 7)

    def test_alarm_console_reads_keep_source_even_when_occurrence_ids_collide(self):
        original, client = self.fixture()
        replacement, other = self.fixture()
        identifiers = []
        for app in (original, replacement):
            monitor = app.state.alarms
            monitor.sample_values = Mock(return_value={'ProcessAlarm': True})
            monitor.sample()
            identifier = monitor.snapshot()['outstanding'][0]['occurrence_id']
            monitor.note(identifier, 'Source-specific recovery note', ('Fixture Operator', 'local'), '1' * 32)
            monitor.shelves.begin(identifier, 900, 'Source-specific investigation', ('Fixture Operator', 'local'), '2' * 32)
            identifiers.append(identifier)
        self.assertEqual(identifiers[0], identifiers[1])
        identifier = identifiers[0]
        paths = ['/api/alarms/occurrences?state=all&shelving=all', '/api/alarms/events?event=operator_note',
                 f'/api/alarms/occurrences/{identifier}', f'/api/alarms/occurrences/{identifier}/notes',
                 '/api/alarms/shelves?after_id=']
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        calls_before = [app.state.alarms.sample_values.call_count for app in (original, replacement)]
        stale = other.post(f'/api/alarms/{identifier}/acknowledge', json={'comment': 'Old screen'},
                           headers={'X-OpenHMI-Project': original.state.project_instance})
        self.assertEqual(stale.status_code, 409)
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [dict(path=path, runtime=True) for path in paths * 4]
                          + [dict(path=f'/api/alarms/{identifier}/acknowledge', options={'method': 'POST'})],
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same, self.wire(stale)])
        for index in (1, 16):
            self.assertEqual([row['data'] for row in result['results'][index:index + 5]],
                             [json.loads(reply['body']) for reply in same])
        for row in result['results'][6:16]:
            self.assertTrue(row['project_context'])
            self.assertNotIn('data', row)
        self.assertEqual([row['project_changed'] for row in result['results'][6:16]], [True] * 5 + [False] * 5)
        self.assertTrue(result['results'][-1]['conflict'])
        self.assertEqual(len(result['calls']), 22, 'Read failures cannot replay acknowledgements')
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance
                            for call in result['calls'][1:]))
        self.assertEqual(calls_before, [app.state.alarms.sample_values.call_count for app in (original, replacement)])
        self.assertEqual(replacement.state.activity.query()['items'], [])
        self.assertIsNone(replacement.state.alarm_queries.detail(identifier)['occurrence']['acknowledged_at'])
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_applied_project_change_is_readable_only_with_coherent_header_body_without_repinning(self):
        app, client = self.fixture()
        replacement, other = self.fixture()
        initial = self.wire(client.get('/api/project'))
        current = self.wire(client.get('/api/project/active'))
        changed = self.wire(other.get('/api/project/active'))
        mismatch = {**changed, 'headers': current['headers']}
        reverse = {**current, 'headers': changed['headers']}
        tag = self.wire(client.get('/api/tags'))
        result = frontend('http_context', requests=[dict(path='/api/project')] + [dict(path='/api/project/active', runtime=True) for _ in range(4)]
                          + [dict(path='/api/tags', runtime=True)], replies=[initial, current, changed, mismatch, reverse, tag])
        self.assertEqual(result['results'][2]['data']['project_instance'], replacement.state.project_instance)
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][3:5]))
        self.assertEqual(result['results'][-1]['data'], json.loads(tag['body']))
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == app.state.project_instance for call in result['calls'][1:]))

    def test_command_reads_reject_foreign_completion_with_same_transaction_id_without_dispatch(self):
        from openhmi.alarms import utc_now
        original, client = self.fixture()
        replacement, other = self.fixture()
        for app, state in ((original, 'uncertain'), (replacement, 'completed')):
            stamp = utc_now()
            with app.state.store.transaction() as db:
                cursor = db.execute('''INSERT INTO command_transaction(operation_id,command_id,channel,signature,
                    definition_json,sequence,state,created_at,updated_at,deadline) VALUES(?,?,?,?,?,?,?,?,?,?)''',
                    ('identity-operation', 'identity_cycle', 'offline', 'fixture', '{}', 1, state, stamp, stamp, stamp))
                self.assertEqual(cursor.lastrowid, 1)
                app.state.commands._update(db, 1, state, 'Offline source-specific evidence', 0 if state == 'completed' else None)
        paths = ['/api/commands?limit=50&command_id=identity_cycle', '/api/commands/1',
                 '/api/commands?command_id=identity_cycle&limit=1']
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        requests = [dict(path=paths[0], runtime=True), dict(path=paths[1], runtime=True),
                    dict(latestCommand='identity_cycle')]
        from unittest.mock import patch
        with patch.object(replacement.state.driver, 'write', side_effect=AssertionError('No command replay')) as write, \
             patch.object(replacement.state.activity, 'run', side_effect=AssertionError('No stale dispatch')) as journal:
            stale = other.post('/api/controls/cycle/activate', json={},
                               headers={'X-OpenHMI-Project': original.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            write.assert_not_called(); journal.assert_not_called()
        result = frontend('http_context', requests=[dict(path='/api/project')] + requests * 4
                          + [dict(path='/api/controls/cycle/activate', options={'method': 'POST'})],
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same, self.wire(stale)])
        for start in (1, 10):
            self.assertEqual([row['data'] for row in result['results'][start:start + 3]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][4:10]))
        self.assertEqual([row['project_changed'] for row in result['results'][4:10]], [True] * 3 + [False] * 3)
        self.assertTrue(result['results'][-1]['conflict'])
        self.assertEqual(len(result['calls']), 14)
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance
                            for call in result['calls'][1:]))
        self.assertEqual(replacement.state.commands.get(1)['state'], 'completed')
        self.assertEqual(replacement.state.activity.query()['items'], [])
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_uninitialized_and_invalid_read_modes_never_dispatch_and_http_errors_remain_errors(self):
        app, client = self.fixture()
        from tests.test_security import bootstrap
        bootstrap(app)
        initial = self.wire(client.get('/api/project'))
        denied = self.wire(client.get('/api/security'))
        self.assertEqual(denied['status'], 401)
        requests = [dict(path='/api/tags', runtime=True), dict(path='/api/tags', options={'projectRead': 'unknown'}),
                    dict(path='/api/tags', options={'projectRead': 'same', 'method': 'POST'}), dict(path='/api/project'),
                    dict(path='/api/security', runtime=True)]
        result = frontend('http_context', requests=requests, replies=[initial, denied])
        self.assertEqual(len(result['calls']), 2)
        self.assertTrue(all('data' not in row for row in result['results'][:3]))
        self.assertTrue(result['results'][0]['project_context'])
        self.assertEqual(result['results'][-1]['status'], 401)
        self.assertNotIn('project_context', result['results'][-1])

    def test_activity_and_diagnostics_helpers_keep_source_across_filtered_pages(self):
        from starlette.requests import Request
        original, client = self.fixture()
        replacement, other = self.fixture()
        for app, entity in ((original, 'Original 设备'), (replacement, 'Foreign 设备')):
            ticket = app.state.activity.start(Request({'type': 'http', 'headers': []}), 'offline_fixture', entity, {})
            app.state.activity.finish(ticket.id, 'succeeded', {}, '')
        self.assertEqual(original.state.activity.query()['items'][0]['id'],
                         replacement.state.activity.query()['items'][0]['id'])
        paths = ['/api/activity?limit=1', '/api/activity?before_id=1&limit=1',
                 '/api/diagnostics?quality=all&offset=0&limit=1', '/api/diagnostics?quality=all&offset=1&limit=1']
        requests = [dict(activity={'options': {'limit': 1}}), dict(activity={'before': 1, 'options': {'limit': 1}}),
                    dict(diagnostics={'criteria': {'quality': 'all'}, 'offset': 0, 'options': {'limit': 1}}),
                    dict(diagnostics={'criteria': {'quality': 'all'}, 'offset': 1, 'options': {'limit': 1}})]
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        result = frontend('http_context', requests=[dict(path='/api/project')] + requests * 4,
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same])
        for start in (1, 13):
            self.assertEqual([row['data'] for row in result['results'][start:start + 4]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][5:13]))
        self.assertEqual([row['project_changed'] for row in result['results'][5:13]], [True] * 4 + [False] * 4)
        self.assertEqual(len(result['calls']), 17)
        for index, call in enumerate(result['calls'][1:]):
            self.assertEqual(call['path'], paths[index % 4])
            self.assertEqual(call['method'], 'GET')
            self.assertEqual(call['headers']['X-OpenHMI-Project'], original.state.project_instance)
        for app in (original, replacement):
            self.assertEqual(len(app.state.activity.query()['items']), 1, 'Read recovery cannot append operator actions')
            app.state.driver.factory.assert_not_called()

    def test_trend_helpers_reject_foreign_history_and_colliding_capture_ids_without_commands(self):
        from unittest.mock import patch
        from openhmi.project_models import Project
        original, client = self.fixture()
        replacement, other = self.fixture()
        for app, value in ((original, 12.5), (replacement, 9876.5)):
            project = app.state.store.snapshot()['active']
            self.assertFalse(project['connections'])
            project['controls'].append({'id': 'identity_trend', 'kind': 'trend', 'label': 'Offline trend',
                'tags': ['TankLevel'], 'recording': {'sample_ms': 100, 'max_samples': 10}})
            app.state.trends.configure(Project.model_validate(project).model_dump())
            app.state.driver.plc_hold = False  # Local memory only, no lifespan/acquisition.
            app.state.driver.sample_snapshot = Mock(return_value={
                'TankLevel': {'value': value, 'quality': 'good', 'timestamp': None}})
            app.state.historian.configure({'tags': [{'tag': 'TankLevel', 'sample_ms': 100, 'deadband': 0}],
                                            'retention_days': 30, 'max_rows': 1000})
            with patch('openhmi.trend_recording.time.time', return_value=100):
                self.assertEqual(app.state.trends.start('identity_trend'), 1)
            for now in (1, 2):
                app.state.historian.sample(now, 99 + now)
                app.state.trends.sample(now, 99 + now)
            with patch('openhmi.trend_recording.time.time', return_value=101):
                app.state.trends.stop('identity_trend', 1)
        paths = ['/api/history?tags=TankLevel&seconds=10&end=101&trend_context=true',
                 '/api/trend-captures/1?seconds=10&end=101', '/api/trends/identity_trend']
        requests = [dict(trendHistory=paths[0]), dict(trendHistory=paths[1]), dict(captureStatus='identity_trend')]
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        self.assertEqual(json.loads(same[0]['body'])['samples'][0]['value'], 12.5)
        self.assertEqual(json.loads(foreign[1]['body'])['samples'][0]['value'], 9876.5)
        with patch.object(replacement.state.trends, 'delete', side_effect=AssertionError('No stale recording command')) as delete:
            stale = other.post('/api/trends/identity_trend', json={'action': 'delete', 'capture_id': 1},
                               headers={'X-OpenHMI-Project': original.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            delete.assert_not_called()
        samples_before = [app.state.driver.sample_snapshot.call_count for app in (original, replacement)]
        result = frontend('http_context', requests=[dict(path='/api/project')] + requests * 4,
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same])
        for start in (1, 10):
            self.assertEqual([row['data'] for row in result['results'][start:start + 3]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][4:10]))
        self.assertEqual([row['project_changed'] for row in result['results'][4:10]], [True] * 3 + [False] * 3)
        self.assertEqual(len(result['calls']), 13)
        self.assertTrue(all(call['method'] == 'GET' and call['headers']['X-OpenHMI-Project'] == original.state.project_instance
                            for call in result['calls'][1:]))
        self.assertEqual(samples_before, [app.state.driver.sample_snapshot.call_count for app in (original, replacement)])
        self.assertEqual(replacement.state.activity.query()['items'], [])
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_recipe_library_and_identity_helpers_reject_reused_revision_ids_from_another_project(self):
        from unittest.mock import patch
        from openhmi.recipe_auth import RecipeUser
        from openhmi.recipe_models import RecipeCreate, RecipeSave
        original, client = self.fixture()
        replacement, other = self.fixture()
        user = RecipeUser('Offline Engineer', frozenset({'engineer', 'approver', 'operator'}))
        for app, title in ((original, 'Original recipe'), (replacement, 'Foreign recipe')):
            content = {'title': title, 'description': 'Offline source fixture', 'parameters': []}
            first = app.state.recipes.create(RecipeCreate(code='IDENTITY', content=content, reason='Initial fixture'), user)
            second = app.state.recipes.save(first['recipe_id'], RecipeSave(expected_latest_revision=first['id'],
                parent_revision=first['id'], content={**content, 'title': title + ' revision 2'}, reason='Fixture revision'), user)
            self.assertEqual((first['id'], second['id']), (1, 2))
        paths = ['/api/recipes', '/api/recipe-auth/session']
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        before = replacement.state.recipes.snapshot()
        with patch.object(replacement.state.recipes, 'save', side_effect=AssertionError('No stale recipe mutation')) as save:
            stale = other.post('/api/recipes/1/revisions', json={'expected_latest_revision': 2, 'parent_revision': 1,
                'content': {'title': 'Old editor draft', 'parameters': []}, 'reason': 'Old project'},
                headers={'X-OpenHMI-Project': original.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            save.assert_not_called()
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [item for _ in range(4) for item in (dict(recipeLibrary=True), dict(recipeSession=True))]
                          + [dict(path='/api/recipes/1/revisions', options={'method': 'POST'})],
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same, self.wire(stale)])
        for start in (1, 7):
            self.assertEqual([row['data'] for row in result['results'][start:start + 2]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][3:7]))
        self.assertEqual([row['project_changed'] for row in result['results'][3:7]], [True] * 2 + [False] * 2)
        self.assertTrue(result['results'][-1]['conflict'])
        self.assertEqual(len(result['calls']), 10)
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance for call in result['calls'][1:]))
        self.assertEqual(replacement.state.recipes.snapshot(), before)
        self.assertEqual(replacement.state.activity.query()['items'], [])
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_transfer_helpers_reject_other_project_records_with_colliding_transaction_ids(self):
        from unittest.mock import patch
        from tests.test_recipe_transfer_contract import recipe_transfer_fixture
        from tests.test_recipe_transfers import content
        original, client, _ = recipe_transfer_fixture(self)
        replacement, other, _ = recipe_transfer_fixture(self)
        for app, current, title in ((original, client, 'Original transfer'), (replacement, other, 'Foreign transfer')):
            self.assertFalse(app.state.store.snapshot()['active']['connections'])
            response = current.post('/api/recipes', json={'code': 'IDENTITY',
                'content': {**content(), 'title': title}, 'reason': 'Offline identity fixture'})
            self.assertEqual(response.status_code, 200, response.text)
            revision = response.json()
            app.state.driver.poll()
            dispatched = current.post('/api/recipe-transfers/product/dispatch', json={
                'revision_id': revision['id'], 'expected_revision_version': revision['version'],
                'expected_project_revision': app.state.store.snapshot()['active_revision'], 'reason': 'Local-memory fixture'})
            self.assertEqual(dispatched.status_code, 200, dispatched.text)
            self.assertEqual(dispatched.json()['transaction']['id'], 1)
            # Seed durable completed evidence without claiming controller acceptance.
            with app.state.store.transaction() as db:
                app.state.commands._update(db, 1, 'completed', 'Offline completed-state fixture', 0)
        paths = ['/api/recipe-transfers?limit=1&verified_profile=product',
                 '/api/recipe-transfers?limit=1&before_id=2&profile_id=product&production_approved=false&verified_profile=product',
                 '/api/recipe-transfers/1']
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        self.assertEqual(json.loads(same[0]['body'])['verified']['snapshot']['content']['title'], 'Original transfer')
        before = replacement.state.recipe_transfers.get(1)
        audit_before = replacement.state.activity.query()['items']
        with patch.object(replacement.state.recipe_transfers, 'submit', side_effect=AssertionError('No stale transfer')) as submit, \
             patch.object(replacement.state.activity, 'run', side_effect=AssertionError('No stale journal operation')) as journal:
            stale = other.post('/api/recipe-transfers/product/dispatch', json={'revision_id': 2,
                'expected_revision_version': 1, 'reason': 'Old project'},
                headers={'X-OpenHMI-Project': original.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            submit.assert_not_called(); journal.assert_not_called()
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [dict(recipeTransfer=path) for path in paths * 4]
                          + [dict(path='/api/recipe-transfers/product/dispatch', options={'method': 'POST'})],
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same, self.wire(stale)])
        for start in (1, 10):
            self.assertEqual([row['data'] for row in result['results'][start:start + 3]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][4:10]))
        self.assertEqual([row['project_changed'] for row in result['results'][4:10]], [True] * 3 + [False] * 3)
        self.assertTrue(result['results'][-1]['conflict'])
        self.assertEqual(len(result['calls']), 14)
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance for call in result['calls'][1:]))
        self.assertEqual(replacement.state.recipe_transfers.get(1), before)
        self.assertEqual(replacement.state.activity.query()['items'], audit_before)
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_image_and_recorded_tag_helpers_reject_foreign_metadata_and_keep_original_query_identity(self):
        from unittest.mock import patch
        original, client = self.fixture()
        replacement, other = self.fixture()
        for app, name, stamp in ((original, 'Original 设备.png', 100), (replacement, 'Foreign 设备.png', 200)):
            with app.state.store.transaction() as db:
                # Metadata fixtures exercise listings, not image decoding or acquisition.
                db.execute('INSERT INTO canvas_image VALUES(?,?,?,?)', ('a' * 64, 'image/png', b'fixture', name))
                for tag in ('设备 A', '设备 B'):
                    db.execute('INSERT INTO tag_history(tag,timestamp,value,quality,source_timestamp) VALUES(?,?,?,?,?)',
                               (tag, stamp, '12.5', 'good', None))
        def pages(current, app):
            return [self.wire(current.get('/api/canvas-images', params={'search': '设备', 'limit': 1})),
                    self.wire(current.get('/api/canvas-images', params={'search': '设备', 'before': 2, 'limit': 1})),
                    *[self.wire(current.get('/api/history/tags', params={'prefix': '设备', 'limit': 1,
                        'project_instance': app.state.project_instance, **({'after': '设备 A'} if after else {})})) for after in (False, True)]]
        same, foreign = pages(client, original), pages(other, replacement)
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        queries = [dict(projectImages={'search': '设备', 'limit': 1}), dict(projectImages={'search': '设备', 'before': 2, 'limit': 1}),
                   *[dict(recordedTags={'prefix': '设备', 'limit': 1, 'projectInstance': original.state.project_instance,
                        **({'after': '设备 A'} if after else {})}) for after in (False, True)]]
        with patch.object(replacement.state.historian, 'recorded_tags', side_effect=AssertionError('No stale history scan')) as scan:
            stale = other.get('/api/history/tags', params={'project_instance': original.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            scan.assert_not_called()
        result = frontend('http_context', requests=[dict(path='/api/project')] + queries * 4,
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same])
        for start in (1, 13):
            self.assertEqual([row['data'] for row in result['results'][start:start + 4]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][5:13]))
        self.assertEqual([row['project_changed'] for row in result['results'][5:13]], [True] * 4 + [False] * 4)
        self.assertEqual(len(result['calls']), 17)
        from urllib.parse import parse_qs, urlsplit
        for call in result['calls'][1:]:
            self.assertEqual(call['method'], 'GET')
            self.assertEqual(call['headers']['X-OpenHMI-Project'], original.state.project_instance)
            if '/api/history/tags?' in call['path']:
                self.assertEqual(parse_qs(urlsplit(call['path']).query)['project_instance'], [original.state.project_instance])
        for app in (original, replacement):
            self.assertEqual(app.state.activity.query()['items'], [])
            app.state.driver.factory.assert_not_called()

    def test_project_history_helpers_reject_foreign_revisions_and_recovery_copies_without_staging(self):
        from unittest.mock import patch
        original, client = self.fixture()
        replacement, other = self.fixture()
        recovery_id = 'c' * 32
        for app, current, title in ((original, client, 'Original history'), (replacement, other, 'Foreign history')):
            state = current.get('/api/project').json()
            project = {**state['draft'], 'title': title}
            saved = current.put('/api/project/draft', json={'expected_revision': state['draft_revision'], 'project': project})
            self.assertEqual(saved.status_code, 200, saved.text)
            applied = current.post('/api/project/apply', json={'expected_revision': saved.json()['draft_revision'], 'reason': title})
            self.assertEqual(applied.status_code, 200, applied.text)
            copy = current.post('/api/project/recoveries', json={'base': state['draft'], 'local': project,
                'base_revision': state['draft_revision'], 'reason': title})
            self.assertEqual(copy.status_code, 200, copy.text)
            with app.state.store.transaction() as db:
                db.execute('UPDATE project_recovery SET id=? WHERE id=?', (recovery_id, copy.json()['id']))
        paths = ['/api/project/revisions', '/api/project/recoveries', '/api/project',
                 '/api/project/revisions/1/compare?scope=screens', '/api/project/revisions/2',
                 '/api/project/recoveries/' + recovery_id]
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        before = replacement.state.store.snapshot()
        with patch.object(replacement.state.store, 'stage', side_effect=AssertionError('No stale stage')) as stage:
            stale = other.post('/api/project/revisions/1/stage', json={'expected_revision': before['draft_revision'],
                'reason': 'Old viewer'}, headers={'X-OpenHMI-Project': original.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            stage.assert_not_called()
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [dict(projectHistory=path) for path in paths * 4]
                          + [dict(path='/api/project/revisions/1/stage', options={'method': 'POST'})],
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same, self.wire(stale)])
        for start in (1, 19):
            self.assertEqual([row['data'] for row in result['results'][start:start + 6]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][7:19]))
        self.assertEqual([row['project_changed'] for row in result['results'][7:19]], [True] * 6 + [False] * 6)
        self.assertTrue(result['results'][-1]['conflict'])
        self.assertEqual(len(result['calls']), 26)
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance for call in result['calls'][1:]))
        self.assertEqual(replacement.state.store.snapshot(), before)
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_engineering_helpers_reject_foreign_cached_routes_and_tags_without_transport(self):
        from unittest.mock import patch
        from tests.test_logix_history import logix_project
        original, client = self.fixture()
        replacement, other = self.fixture()
        for app, label in ((original, 'Original'), (replacement, 'Foreign')):
            project = logix_project()
            project['connections'][0]['name'] = label + ' cached route'
            app.state.driver.plc_hold = False  # Construct cached owners only; no lifespan or polling.
            app.state.driver.configure(project)
            connection = app.state.driver.connections['plc']
            connection.metadata = {'Cached': {'address': label + 'Cached', 'type': 'string', 'plc_type': 'STRING',
                'external_access': 'Read Only', 'string_capacity_bytes': 82}}
        paths = ['/api/connections', '/api/connections/plc/browse']
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        self.assertEqual(json.loads(same[1]['body'])['tags'][0]['address'], 'OriginalCached')
        with patch.object(replacement.state.driver, 'status', wraps=replacement.state.driver.status) as status:
            stale = other.get('/api/connections', headers={'X-OpenHMI-Project': original.state.project_instance})
            self.assertEqual(stale.status_code, 200)
            self.assertEqual(stale.headers['x-openhmi-project'], replacement.state.project_instance)
            status.assert_called_once()
        not_found = self.wire(client.get('/api/connections/missing/browse'))
        self.assertEqual(not_found['status'], 404)
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [item for _ in range(4) for item in (dict(connections=True), dict(browseConnection='plc'))]
                          + [dict(connections=True), dict(browseConnection='missing')],
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing, *same, self.wire(stale), not_found])
        for start in (1, 7):
            self.assertEqual([row['data'] for row in result['results'][start:start + 2]],
                             [json.loads(reply['body']) for reply in same])
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][3:7]))
        self.assertEqual([row['project_changed'] for row in result['results'][3:7]], [True] * 2 + [False] * 2)
        self.assertTrue(result['results'][-2]['project_context'])
        self.assertTrue(result['results'][-2]['project_changed'])
        self.assertNotIn('data', result['results'][-2])
        self.assertEqual(result['results'][-1]['status'], 404)
        self.assertNotIn('project_context', result['results'][-1])
        self.assertEqual(len(result['calls']), 11, 'Browse/status errors must not dispatch automatic requests')
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance for call in result['calls'][1:]))
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_security_admin_helpers_reject_foreign_accounts_without_replaying_changes(self):
        from unittest.mock import patch
        from openhmi.security_routes import SecurityChange
        from tests.test_security import bootstrap, PASSWORD, FakeWindows
        original, client = self.fixture()
        replacement, other = self.fixture()
        for app, current, name in ((original, client, 'OriginalGroup'), (replacement, other, 'ForeignGroup')):
            bootstrap(app)
            security = app.state.security
            security.windows = FakeWindows()
            security.change(SecurityChange(operation='group', expected_version=security.snapshot()['version'],
                name=name, permissions=['runtime.operate'], reason='Offline group fixture'), 'test-console')
            security.change(SecurityChange(operation='binding', expected_version=security.snapshot()['version'],
                account='EXAMPLE\\Maintainers', kind='group', group='Operators', reason='Offline Windows fixture'), 'test-console')
            self.assertEqual(current.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).status_code, 200)
        initial = self.wire(client.get('/api/project'))
        same = self.wire(client.get('/api/security'))
        foreign = self.wire(other.get('/api/security'))
        missing = {**same, 'headers': {key: value for key, value in same['headers'].items() if key != 'x-openhmi-project'}}
        self.assertEqual((same['status'], foreign['status']), (200, 200))
        before = replacement.state.security.snapshot()
        with patch.object(replacement.state.security, 'change', side_effect=AssertionError('No stale security update')) as change:
            stale = other.put('/api/security', json={'operation': 'group', 'name': 'OldEditor',
                'expected_version': before['version'], 'permissions': [], 'reason': 'Old project'},
                headers={'X-OpenHMI-Project': original.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            change.assert_not_called()
        anonymous = TestClient(original)
        self.addCleanup(anonymous.close)
        denied = self.wire(anonymous.get('/api/security'))
        self.assertEqual(denied['status'], 401)
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [dict(securityAdmin=True)] * 4
                          + [dict(path='/api/security', options={'method': 'PUT'}), dict(securityAdmin=True)],
                          replies=[initial, same, foreign, missing, same, self.wire(stale), denied])
        for index in (1, 4): self.assertEqual(result['results'][index]['data'], json.loads(same['body']))
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][2:4]))
        self.assertEqual([row['project_changed'] for row in result['results'][2:4]], [True, False])
        self.assertTrue(result['results'][5]['conflict'])
        self.assertEqual(result['results'][6]['status'], 401)
        self.assertEqual(len(result['calls']), 7)
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance for call in result['calls'][1:]))
        self.assertEqual(replacement.state.security.snapshot(), before)
        self.assertNotIn('password_hash', same['body'])
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_security_admin_consumed_shapes_validate_actual_snapshot_and_reject_malformed_fields(self):
        from copy import deepcopy
        from tests.test_security import bootstrap
        app, _ = self.fixture()
        bootstrap(app)
        actual = app.state.security.snapshot()
        legacy = deepcopy(actual)
        legacy['audit'][0]['actor'] = None
        invalid = [None, {}, {**actual, 'version': 0}, {**actual, 'version': 2**53},
                   {**actual, 'groups': [None]}, {**actual, 'users': [None]}, {**actual, 'bindings': [None]},
                   {**actual, 'audit': [None]}, {**actual, 'permissions': {}},
                   {**actual, 'windows_available': 'yes'}, {**actual, 'windows_enabled': 0}]
        for path, value in [(('groups', 0, 'permissions'), {}), (('groups', 0, 'color'), None),
                            (('users', 0, 'groups'), None), (('users', 0, 'enabled'), 'true'),
                            (('audit', 0, 'details'), None), (('audit', 0, 'details', 'reason'), {})]:
            item = deepcopy(actual)
            parent = item
            for key in path[:-1]: parent = parent[key]
            parent[path[-1]] = value
            invalid.append(item)
        result = frontend('security_admin_snapshots', snapshots=[actual, legacy, *invalid])
        self.assertEqual(result[:2], [dict(valid=True, same=True)] * 2)
        self.assertTrue(all(not row['valid'] and row['error'] == 'Invalid security administration response' for row in result[2:]))

    def test_publication_status_rejects_foreign_or_missing_source_without_lease_requests(self):
        original, client = self.fixture()
        replacement, other = self.fixture()
        import time
        for app, username in ((original, 'Original station'), (replacement, 'Foreign station')):
            app.state.identity_publisher.owner = (b'offline-fixture', 'same-station')
            app.state.identity_publisher.deadline = time.monotonic() + 60
            app.state.identity_publisher.state = dict(status='published', error=None, username=username, privileges=9)
        same = self.wire(client.get('/api/security/publication'))
        foreign = self.wire(other.get('/api/security/publication'))
        missing = {**same, 'headers': {key: value for key, value in same['headers'].items()
                                      if key != 'x-openhmi-project'}}
        self.assertEqual((same['status'], foreign['status']), (200, 200))
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [dict(publication=True)] * 4,
                          replies=[self.wire(client.get('/api/project')), same, foreign, missing, same])
        for index in (1, 4): self.assertEqual(result['results'][index]['data'], json.loads(same['body']))
        self.assertTrue(all(row.get('project_context') and 'data' not in row for row in result['results'][2:4]))
        self.assertEqual([row['project_changed'] for row in result['results'][2:4]], [True, False])
        self.assertEqual(len(result['calls']), 5)
        self.assertTrue(all(call['method'] == 'GET' for call in result['calls']))
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.state.project_instance
                            for call in result['calls'][1:]))
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()
