"""Production browser import boundary and strict Python recovery request parity."""
import copy
import json
import unittest

from pydantic import ValidationError
from openhmi.project_models import Project, RecoveryRequest, MergeRequest
from tests.test_frontend_contract import frontend


class RecoveryImportTests(unittest.TestCase):
    def setUp(self):
        project = Project(title='Import fixture', controls=[]).model_dump(mode='json')
        self.copy = dict(format='OpenHMI-recovery', version=1, project_id='project',
                         base_revision=7, base=project, local={**project, 'title': 'Pending import'})

    def read(self, document, **options):
        return frontend('recovery_import', text=json.dumps(document), project_id='project', **options)

    def test_current_and_legacy_envelopes_emit_strict_python_requests_without_metadata(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                document = copy.deepcopy(self.copy)
                document['browser_key'] = 'untrusted-local-key'
                if legacy:
                    del document['project_id']
                result = self.read(document)
                candidate = result['candidate']
                self.assertEqual(set(candidate), {'base', 'local', 'base_revision'})
                self.assertTrue(result['read'])
                stored = RecoveryRequest.model_validate({**candidate, 'reason': 'Imported recovery'})
                merged = MergeRequest.model_validate({**candidate, 'reason': 'Imported recovery', 'expected_revision': 8})
                self.assertEqual(stored.local.title, 'Pending import')
                self.assertEqual(merged.base_revision, 7)

    def test_invalid_envelope_and_unsafe_revision_are_rejected_before_review(self):
        documents = [None, [], {}, {**self.copy, 'version': 2}, {**self.copy, 'base': []},
                     {**self.copy, 'local': {'title': 'Missing controls'}},
                     *({**self.copy, 'base_revision': value} for value in (True, '7', 0, -1, 1.5, 9007199254740992)),
                     *({**self.copy, 'project_id': value} for value in (None, '', 42))]
        for document in documents:
            with self.subTest(document=document):
                self.assertEqual(self.read(document)['error'], 'Choose an OpenHMI local recovery JSON export')
        self.assertIn('different project', self.read({**self.copy, 'project_id': 'foreign'})['error'])
        self.assertEqual(frontend('recovery_import', text='{broken', project_id='project')['error'], 'Recovery file is not valid JSON')

    def test_size_preflight_and_read_error_are_distinct(self):
        maximum = 32 * 1024 * 1024
        self.assertIn('candidate', self.read(self.copy, size=maximum))
        self.assertEqual(self.read(self.copy, size=maximum + 1), {'error': 'Recovery JSON exceeds 32 MiB', 'read': False})
        self.assertEqual(self.read(self.copy, read_error=True), {'error': 'Recovery file could not be read. Choose it again.', 'read': True})

    def test_python_remains_authoritative_for_project_content(self):
        document = copy.deepcopy(self.copy)
        document['local']['controls'] = [{'kind': 'unknown-control', 'id': 'invalid'}]
        candidate = self.read(document)['candidate']
        with self.assertRaises(ValidationError):
            RecoveryRequest.model_validate({**candidate, 'reason': 'Invalid project'})
