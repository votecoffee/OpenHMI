"""Offline workspace replies through the production JavaScript source guards."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from openhmi.workspace import ProjectWorkspace
from tests.test_frontend_contract import frontend


class WorkspaceReadIdentityTests(unittest.TestCase):
    def fixture(self, label):
        directory = self.enterContext(TemporaryDirectory())
        workspace = ProjectWorkspace(Path(directory) / 'Original.openhmi.sqlite3', hold_connections=True)
        self.addCleanup(workspace.current.state.store.close)
        self.addCleanup(workspace.current.state.driver.close)
        workspace.current.state.driver.factory = Mock(side_effect=AssertionError('Offline test cannot contact a PLC'))
        workspace.create(label, label + ' machine')
        (workspace.root / 'Retained.openhmi.hold').write_bytes(label.encode())
        client = TestClient(workspace)  # No lifespan/background polling.
        self.addCleanup(client.close)
        return workspace, client

    @staticmethod
    def wire(response):
        return dict(status=response.status_code, headers=dict(response.headers), body=response.text)

    def test_overlapping_names_cannot_adopt_foreign_library_or_artifacts_or_replay_operations(self):
        original, client = self.fixture('OriginalOnly')
        replacement, other = self.fixture('ForeignOnly')
        paths = ['/api/workspace', '/api/workspace/artifacts?limit=1']
        same = [self.wire(client.get(path)) for path in paths]
        foreign = [self.wire(other.get(path)) for path in paths]
        missing = [{**reply, 'headers': {key: value for key, value in reply['headers'].items()
                                       if key != 'x-openhmi-project'}} for reply in same]
        self.assertTrue(all(reply['status'] == 200 for reply in same + foreign))
        self.assertEqual(json.loads(same[0]['body'])['current'], json.loads(foreign[0]['body'])['current'])
        self.assertNotEqual(same[0]['body'], foreign[0]['body'])
        self.assertNotEqual(same[1]['body'], foreign[1]['body'])
        stale_reads = [self.wire(other.get(path, headers={
            'X-OpenHMI-Project': original.current.state.project_instance})) for path in paths]
        with patch.object(replacement, 'create', side_effect=AssertionError('No stale create')) as create:
            stale = other.post('/api/workspace/create', json={'name': 'Stale', 'title': 'Old viewer'},
                               headers={'X-OpenHMI-Project': original.current.state.project_instance})
            self.assertEqual(stale.status_code, 409)
            create.assert_not_called()
        queries = [dict(workspaceLibrary=True), dict(workspaceArtifacts={'limit': 1})]
        result = frontend('http_context', requests=[dict(path='/api/project')] + queries * 5
                          + [dict(path='/api/workspace/create', options={'method': 'POST'})],
                          replies=[self.wire(client.get('/api/project')), *same, *foreign, *missing,
                                   *same, *stale_reads, self.wire(stale)])
        for start in (1, 7):
            self.assertEqual([row['data'] for row in result['results'][start:start + 2]],
                             [json.loads(reply['body']) for reply in same])
        for start, changed in ((3, True), (5, False), (9, True)):
            for row in result['results'][start:start + 2]:
                self.assertTrue(row['project_context'])
                self.assertEqual(row['project_changed'], changed)
                self.assertNotIn('data', row)
        self.assertTrue(result['results'][-1]['conflict'])
        self.assertEqual(len(result['calls']), 12, 'Source failures must not dispatch automatic requests')
        self.assertTrue(all(call['headers']['X-OpenHMI-Project'] == original.current.state.project_instance
                            for call in result['calls'][1:]))
        self.assertEqual(result['calls'][2]['path'], paths[1])
        original.current.state.driver.factory.assert_not_called()
        replacement.current.state.driver.factory.assert_not_called()

    def test_workspace_denial_and_shape_errors_keep_existing_status_and_validation(self):
        from tests.test_security import bootstrap
        workspace, client = self.fixture('OriginalOnly')
        initial = self.wire(client.get('/api/project'))
        malformed_library = self.wire(client.get('/api/workspace'))
        malformed_library['body'] = json.dumps({'projects': []})
        malformed_artifacts = self.wire(client.get('/api/workspace/artifacts'))
        malformed_artifacts['body'] = json.dumps({'items': [None], 'next_after': None, 'scan_limited': False})
        bootstrap(workspace.current)
        denied = [self.wire(client.get(path)) for path in ('/api/workspace', '/api/workspace/artifacts')]
        self.assertEqual([reply['status'] for reply in denied], [401, 401])
        result = frontend('http_context', requests=[dict(path='/api/project')]
                          + [dict(workspaceLibrary=True), dict(workspaceArtifacts={})] * 2,
                          replies=[initial, malformed_library, malformed_artifacts, *denied])
        self.assertEqual([row['error'] for row in result['results'][1:3]],
                         ['Project library response is invalid', 'Project file inventory response is invalid'])
        self.assertEqual([row['status'] for row in result['results'][3:]], [401, 401])
        self.assertEqual(len(result['calls']), 5)
        self.assertTrue(all(call['method'] == 'GET' for call in result['calls']))
        workspace.current.state.driver.factory.assert_not_called()
