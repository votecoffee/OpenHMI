"""Actual SQL/HTTP comparison payloads through the production browser validator."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from openhmi.server import create_app
from tests.test_frontend_contract import frontend


class RevisionComparisonTests(unittest.TestCase):
    def test_sql_backed_http_comparisons_match_browser_contract_in_both_scopes(self):
        with TemporaryDirectory() as directory:
            app = create_app(Path(directory) / 'comparison.sqlite3')
            try:
                with closing(TestClient(app)) as client:
                    initial = client.get('/api/project').json()
                    project = deepcopy(initial['draft']); project['title'] = 'Changed station'
                    saved = client.put('/api/project/draft', json={'project': project, 'expected_revision': initial['draft_revision']})
                    saved.raise_for_status()
                    applied = client.post('/api/project/apply', json={'expected_revision': saved.json()['draft_revision']})
                    applied.raise_for_status()
                    for scope in ('screens', 'project'):
                        with self.subTest(scope=scope):
                            response = client.get(f"/api/project/revisions/{initial['active_revision']}/compare", params={'scope': scope})
                            response.raise_for_status()
                            self.assertEqual(response.headers['X-OpenHMI-Project'], initial['project_instance'])
                            payload = response.json()
                            self.assertIn('/title', [item['path'] for item in payload['changes']])
                            self.assertIn('/title', [item['path'] for item in payload['active_changes']])
                            self.assertEqual(frontend('revision_comparison', payloads=[payload], revision=initial['active_revision'], scope=scope), [True])
            finally:
                app.state.driver.close()
                app.state.store.close()

    def test_context_and_rendered_fields_reject_malformed_values_but_allow_json_values(self):
        payload = dict(scope='screens', draft_revision=2, revision={'revision': 1, 'project': {'controls': []}}, changes=[], active_changes=[])
        valid = [deepcopy(payload)]
        for value in (None, False, 0, '', [], {}, {'nested': [1, None]}):
            item = deepcopy(payload)
            item['changes'] = [{'path': '/value', 'before': {'exists': False}, 'after': {'exists': True, 'value': value}}]
            valid.append(item)
        metadata = deepcopy(payload); metadata['revision'].update(actor=None, provider=None)
        valid.append(metadata)
        invalid = [None, [], {}, {**payload, 'revision': None}, {**payload, 'scope': 'project'},
                   {**payload, 'changes': {}}, {**payload, 'active_changes': [None]}]
        for revision in (True, 0, -1, 1.5, '2', 9007199254740992):
            invalid.append({**payload, 'draft_revision': revision})
        for revision in (None, {'revision': 2, 'project': {'controls': []}}, {'revision': 1, 'project': []}):
            invalid.append({**payload, 'revision': revision})
        for change in (None, {}, {'path': 1, 'before': {'exists': False}, 'after': {'exists': False}},
                       {'path': '/x', 'before': {'exists': True}, 'after': {'exists': False}},
                       {'path': '/x', 'before': {'exists': 'yes'}, 'after': {'exists': False}}):
            invalid.append({**payload, 'changes': [change]})
        self.assertEqual(frontend('revision_comparison', payloads=valid + invalid, revision=1, scope='screens'),
                         [True] * len(valid) + [False] * len(invalid))
        self.assertEqual(frontend('revision_comparison', payloads=[payload], revision=True, scope='screens'), [False])
