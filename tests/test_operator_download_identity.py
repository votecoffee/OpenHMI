"""Source-pinned operator exports; SQL fixtures use local simulator tags only."""
from contextlib import ExitStack
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from tests.test_frontend_contract import frontend
from tests.test_recipe_transfer_contract import recipe_transfer_fixture


class OperatorDownloadIdentityTests(unittest.TestCase):
    def fixture(self, label):
        app, client, revision = recipe_transfer_fixture(self)
        app.state.driver.poll()
        reply = client.post('/api/recipe-transfers/product/dispatch', json={
            'revision_id': revision['id'], 'expected_revision_version': revision['version'],
            'expected_project_revision': app.state.store.snapshot()['active_revision'], 'reason': label})
        self.assertEqual(reply.status_code, 200, reply.text)
        self.assertEqual(reply.json()['transfer']['id'], 1)
        self.assertEqual(reply.json()['transaction']['id'], 1)
        app.state.alarms.sample_values = Mock(return_value={'ProcessAlarm': True})
        app.state.alarms.sample()
        return app, client

    @staticmethod
    def wire(response):
        return dict(status=response.status_code, headers=dict(response.headers), body=response.text)

    def test_generated_links_bind_to_real_exports_and_reject_foreign_reused_ids_before_reads(self):
        original, client = self.fixture('Original copy')
        replacement, other = self.fixture('Foreign copy')
        generated = frontend('operator_download_paths', initial=self.wire(client.get('/api/project')))
        self.assertEqual(generated['errors'], [None] * 5)
        self.assertEqual(len(generated['calls']), 1, 'Generating links cannot fetch or dispatch exports')
        paths = generated['paths']
        with patch.object(original.state.driver, 'write', side_effect=AssertionError('No export writes')) as write:
            for path in paths:
                params = parse_qs(urlsplit(path).query)
                self.assertEqual(params['project_instance'], [original.state.project_instance])
                reply = client.get(path)
                self.assertEqual(reply.status_code, 200, reply.text)
                self.assertEqual(reply.headers['x-openhmi-project'], original.state.project_instance)
                self.assertIn('attachment;', reply.headers['content-disposition'])
                # Existing API callers may omit the new optional source query.
                unscoped = path.replace('&project_instance=' + original.state.project_instance, '').replace(
                    '?project_instance=' + original.state.project_instance, '')
                self.assertEqual(client.get(unscoped).status_code, 200)
            write.assert_not_called()
        with ExitStack() as stack:
            reads = [stack.enter_context(patch.object(owner, name, side_effect=AssertionError('No foreign export read')))
                     for owner, name in [(replacement.state.activity, 'query'), (replacement.state.alarm_queries, 'history'),
                                         (replacement.state.driver, 'sample_snapshot'), (replacement.state.commands, 'get'),
                                         (replacement.state.recipe_transfers, 'get')]]
            for path in paths:
                reply = other.get(path)
                self.assertEqual(reply.status_code, 409, reply.text)
                self.assertEqual(reply.headers['x-openhmi-project'], replacement.state.project_instance)
                self.assertNotIn('content-disposition', reply.headers)
            for read in reads: read.assert_not_called()
        recovered = client.get(paths[-1])
        self.assertEqual(recovered.status_code, 200)
        self.assertEqual(recovered.json()['transfer']['snapshot']['transfer_reason'], 'Original copy')
        original.state.driver.factory.assert_not_called(); replacement.state.driver.factory.assert_not_called()

    def test_existing_permissions_precede_source_fencing_on_protected_exports(self):
        from tests.test_security import bootstrap
        app, client = self.fixture('Permission fixture')
        paths = frontend('operator_download_paths', initial=self.wire(client.get('/api/project')))['paths']
        bootstrap(app)
        for path in (paths[0], *paths[2:]):  # Alarm review remains an existing public read.
            denied = client.get(path)
            stale = client.get(path.replace(app.state.project_instance, 'f' * 32))
            self.assertIn(denied.status_code, (401, 403))
            self.assertEqual(stale.status_code, denied.status_code)
            self.assertNotIn('content-disposition', stale.headers)
        app.state.driver.factory.assert_not_called()

    def test_pure_link_builders_preserve_filters_and_reject_uninitialized_or_conflicting_sources(self):
        missing = frontend('operator_download_paths', initialize=False)
        self.assertEqual(missing['paths'], [None] * 5)
        self.assertTrue(all(row['project_context'] for row in missing['errors']))
        self.assertEqual(missing['calls'], [])
        app, client = self.fixture('Encoding fixture')
        result = frontend('operator_download_paths', initial=self.wire(client.get('/api/project')),
                          filters={'search': '设备,+%? Δ', 'actor': 'Operator Δ'}, criteria={'search': '设备,+%? Δ', 'quality': 'bad'},
                          direct=['/api/activity.csv?project_instance=' + 'f' * 32, 'https://example.invalid/api/activity.csv'])
        for path in result['paths'][:3]: self.assertEqual(parse_qs(urlsplit(path).query)['search'], ['设备,+%? Δ'])
        self.assertTrue(result['errors'][-2]['project_context'])
        self.assertIn('Unsupported project download', result['errors'][-1]['message'])
        self.assertEqual(len(result['calls']), 1)
