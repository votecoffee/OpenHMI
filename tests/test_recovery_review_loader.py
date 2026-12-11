"""Deterministic completion ordering through the production recovery loader."""
import unittest
from tests.test_frontend_contract import frontend


class RecoveryReviewLoaderTests(unittest.TestCase):
    def test_latest_file_or_server_selection_owns_candidates_and_errors(self):
        for scenario, title, reads in (
            ('file-reorder', 'Latest file', 1), ('file-error', 'Latest file', 1),
            ('file-vs-server', 'Latest server', 0), ('project-reorder', 'Latest file', 2),
            ('server-reorder', 'Latest server', 0),
        ):
            with self.subTest(scenario=scenario):
                self.assertEqual(frontend('recovery_review_loader', scenario=scenario),
                                 {'events': [{'title': title, 'revision': 2}], 'projectReads': reads})

    def test_invalidating_pending_file_project_or_server_reads_emits_no_candidate_or_error(self):
        for scenario, reads in (('invalidate-file', 0), ('invalidate-project', 1), ('invalidate-server', 0)):
            with self.subTest(scenario=scenario):
                self.assertEqual(frontend('recovery_review_loader', scenario=scenario), {'events': [], 'projectReads': reads})

    def test_current_request_errors_remain_visible(self):
        for scenario, message in (('current-error', 'Recovery file is not valid JSON'), ('server-error', 'Server copy unavailable')):
            with self.subTest(scenario=scenario):
                self.assertEqual(frontend('recovery_review_loader', scenario=scenario),
                                 {'events': [{'error': message}], 'projectReads': 0})
