"""Offline SQL/HTTP CSV sources and browser download admission contracts."""
import csv
from io import StringIO
import json
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from openhmi.project_models import Project
from openhmi.server import create_app
from tests.test_frontend_contract import frontend


class CsvExportIdentityTests(unittest.TestCase):
    def fixture(self, value):
        app = create_app(hold_connections=True)
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory = Mock(side_effect=AssertionError('Offline test cannot contact a PLC'))
        project = app.state.store.snapshot()['active']
        self.assertFalse(project['connections'])
        project['controls'].append({'id': 'csv_trend', 'kind': 'trend', 'label': 'Offline trend',
            'tags': ['TankLevel'], 'recording': {'sample_ms': 100, 'max_samples': 10}})
        app.state.trends.configure(Project.model_validate(project).model_dump())
        app.state.driver.plc_hold = False  # Local memory only; no lifespan or polling.
        app.state.driver.sample_snapshot = Mock(return_value={
            'TankLevel': {'value': value, 'quality': 'good', 'timestamp': None}})
        with app.state.store.transaction() as db:
            db.execute('INSERT INTO tag_history(tag,timestamp,value,quality,source_timestamp) VALUES(?,?,?,?,?)',
                       ('TankLevel', 100, json.dumps(value), 'good', None))
        with patch('openhmi.trend_recording.time.time', return_value=100):
            self.assertEqual(app.state.trends.start('csv_trend'), 1)
        app.state.trends.sample(1, 100)
        with patch('openhmi.trend_recording.time.time', return_value=101):
            app.state.trends.stop('csv_trend', 1)
        client = TestClient(app)
        self.addCleanup(client.close)
        return app, client

    @staticmethod
    def wire(response):
        return dict(status=response.status_code, headers=dict(response.headers), body=response.text)

    def test_download_query_rejects_another_projects_reused_tag_and_capture_before_export(self):
        original, client = self.fixture(12.5)
        replacement, other = self.fixture(9876.5)
        paths = ['/api/history.csv?tags=TankLevel&start=99&end=101',
                 '/api/history/full.csv?tags=TankLevel&start=99&end=101', '/api/trend-captures/1/csv']
        for app, current, value in ((original, client, '12.5'), (replacement, other, '9876.5')):
            for path in paths:
                reply = current.get(path + ('&' if '?' in path else '?') + 'project_instance=' + app.state.project_instance)
                self.assertEqual(reply.status_code, 200, reply.text)
                self.assertEqual(reply.headers['x-openhmi-project'], app.state.project_instance)
                rows = list(csv.DictReader(StringIO(reply.text)))
                self.assertEqual(rows[0]['value'], value)
        with patch.object(replacement.state.historian, 'query', side_effect=AssertionError('No foreign history query')) as query, \
             patch.object(replacement.state.historian, 'export_batches', side_effect=AssertionError('No foreign staging')) as batches, \
             patch.object(replacement.state.trends, 'csv', side_effect=AssertionError('No foreign capture export')) as capture:
            for path in paths:
                reply = other.get(path + ('&' if '?' in path else '?') + 'project_instance=' + original.state.project_instance)
                self.assertEqual(reply.status_code, 409, reply.text)
            query.assert_not_called(); batches.assert_not_called(); capture.assert_not_called()
        self.assertTrue(replacement.state.historian.export_slot.acquire(blocking=False))
        replacement.state.historian.export_slot.release()
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_fetched_csv_rejects_source_or_file_errors_cancels_bodies_and_recovers_without_retry(self):
        original, client = self.fixture(12.5)
        _, other = self.fixture(9876.5)
        path = '/api/history.csv?tags=TankLevel&start=99&end=101'
        same = self.wire(client.get(path))
        foreign = self.wire(other.get(path))
        missing = {**same, 'headers': {key: value for key, value in same['headers'].items() if key != 'x-openhmi-project'}}
        html = {**same, 'headers': {**same['headers'], 'content-type': 'text/html'}, 'body': '<html>Login</html>'}
        inline = {**same, 'headers': {key: value for key, value in same['headers'].items() if key != 'content-disposition'}}
        denied = dict(status=403, headers={}, body='Forbidden')
        truncated = {**same, 'headers': {**same['headers'], 'x-openhmi-truncated': 'true'}}
        replies = [same, foreign, missing, html, inline, denied, truncated, same]
        result = frontend('csv_exports', paths=[path] * len(replies),
                          replies=[self.wire(client.get('/api/project')), *replies])
        for index in (0, 7): self.assertEqual(result['results'][index]['body'], same['body'])
        self.assertEqual([row.get('project_context') for row in result['results'][1:3]], [True, True])
        self.assertTrue(all('body' not in row for row in result['results'][1:6]))
        self.assertEqual(result['results'][5]['status'], 403)
        self.assertEqual(result['results'][6]['truncated'], 'true')
        self.assertEqual(result['cancelled'], [2, 3, 4, 5, 6])
        self.assertEqual(len(result['calls']), 9, 'Rejected exports must never trigger another request')
        for call in result['calls'][1:]:
            self.assertEqual(call['headers']['X-OpenHMI-Project'], original.state.project_instance)
            self.assertIn('project_instance=' + original.state.project_instance, call['path'])
            self.assertEqual(call['cache'], 'no-store')
            self.assertTrue(call['timed'])

    def test_missing_pin_or_conflicting_url_source_never_dispatches_a_csv_request(self):
        result = frontend('csv_exports', initialize=False, paths=['/api/history.csv?tags=A'], replies=[])
        self.assertTrue(result['results'][0]['project_context'])
        self.assertEqual(result['calls'], [])
        app, client = self.fixture(12.5)
        result = frontend('csv_exports', paths=['/api/history.csv?tags=A&project_instance=' + 'f' * 32],
                          replies=[self.wire(client.get('/api/project'))])
        self.assertTrue(result['results'][0]['project_context'])
        self.assertEqual(len(result['calls']), 1)
        app.state.driver.factory.assert_not_called()
