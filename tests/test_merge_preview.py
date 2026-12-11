"""Real SQL/HTTP merge previews and the browser's rendered/choice contract."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from openhmi.server import create_app
from tests.test_frontend_contract import frontend


class MergePreviewTests(unittest.TestCase):
    def test_real_http_conflicts_and_selected_choices_match_browser_without_mutation(self):
        with TemporaryDirectory() as directory:
            app = create_app(Path(directory) / 'merge-preview.sqlite3')
            try:
                with closing(TestClient(app)) as client:
                    initial = client.get('/api/project').json()
                    base = initial['draft']
                    local = {**deepcopy(base), 'title': 'Local draft'}
                    current = {**deepcopy(base), 'title': 'Current draft'}
                    saved = client.put('/api/project/draft', json={'project': current, 'expected_revision': initial['draft_revision']})
                    saved.raise_for_status()
                    for choices in ({}, {'/title': 'local'}, {'/title': 'current'}):
                        with self.subTest(choices=choices):
                            response = client.post('/api/project/merge-preview', json={'base': base, 'local': local, 'choices': choices})
                            response.raise_for_status()
                            self.assertEqual(response.headers['X-OpenHMI-Project'], initial['project_instance'])
                            payload = response.json()
                            self.assertEqual(payload['complete'], bool(choices))
                            self.assertEqual(payload['conflicts'][0]['choice'], choices.get('/title'))
                            self.assertEqual(frontend('merge_previews', payloads=[payload], choices=choices), [True])
                    after = client.get('/api/project').json()
                    self.assertEqual(after['draft_revision'], saved.json()['draft_revision'])
                    self.assertEqual(after['active_revision'], initial['active_revision'])
                    self.assertEqual(after['draft']['title'], 'Current draft')
            finally:
                app.state.driver.close()
                app.state.store.close()

    def test_rendered_values_completion_and_conflict_choices_are_validated(self):
        shown = lambda value: {'exists': True, 'value': value}
        conflict = dict(path='/title', base=shown(None), local=shown('Local'), current={'exists': False}, choice=None)
        clean = dict(project={'controls': []}, draft_revision=2, changes=[], conflicts=[], complete=True)
        unresolved = {**deepcopy(clean), 'conflicts': [conflict], 'complete': False}
        self.assertEqual(frontend('merge_previews', payloads=[clean, unresolved], choices={}), [True, True])
        for selected in ('local', 'current'):
            resolved = {**deepcopy(unresolved), 'complete': True}
            resolved['conflicts'][0]['choice'] = selected
            self.assertEqual(frontend('merge_previews', payloads=[resolved], choices={'/title': selected}), [True])
            self.assertEqual(frontend('merge_previews', payloads=[resolved], choices={}), [False])
        bad = [None, {}, {**clean, 'conflicts': None}, {**clean, 'complete': 'true'}, {**clean, 'complete': False},
               {**clean, 'project': None}, {**clean, 'draft_revision': True}, {**clean, 'draft_revision': 9007199254740992},
               {**unresolved, 'complete': True}, {**unresolved, 'conflicts': [conflict, conflict]},
               {**clean, 'changes': [{'path': '/x', 'before': {'exists': True}, 'after': shown(0)}]},
               {**unresolved, 'conflicts': [{**conflict, 'choice': 'invalid'}]}]
        self.assertEqual(frontend('merge_previews', payloads=bad, choices={}), [False] * len(bad))
        self.assertEqual(frontend('merge_previews', payloads=[clean], choices={'/unknown': 'local'}), [False])
