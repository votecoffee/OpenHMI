"""Focused merge review, cached change display and the actual recovery download helper."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class MergeReviewContractTests(unittest.TestCase):
    def test_values_bounded_tables_initial_dialog_and_lossless_download(self):
        project = Project(title='Base', controls=[]).model_dump()
        # Export must preserve incomplete, not-yet-valid local editor data too.
        candidate = dict(base_revision=7, project_id='a' * 32, base=project,
                         local={**project, 'title': '设备', 'custom': {'false': False, 'zero': 0, 'text': '001'}})
        values = [dict(exists=False)] + [dict(exists=True, value=value) for value in (None, False, 0, '', '001设备', '<script>', 'X' * 850)]
        changes = [dict(path='/field' + str(index), before=dict(exists=False), after=dict(exists=True, value=index)) for index in range(501)]
        result = frontend('merge_review', candidate=candidate, values=values,
                          lists=[[], [dict(path='/unsafe', before=values[5], after=values[6])], changes])
        self.assertTrue(result['compatible']); self.assertTrue(result['unchanged'])
        self.assertEqual(result['canonical'], result['legacy'])
        self.assertIn('Comparing against the current server draft', result['canonical'])
        self.assertIn('Export local recovery JSON', result['canonical'])
        self.assertNotIn('Save reviewed merged draft', result['canonical'])
        self.assertEqual(result['values'][:6], ['(absent)', 'null', 'false', '0', '""', '"001设备"'])
        self.assertEqual(result['values'][-1], ('"' + 'X' * 850 + '"')[:800] + ' … (export the full candidate to inspect)')
        self.assertIn('No differences.', result['tables'][0])
        self.assertIn('&lt;script&gt;', result['tables'][1]); self.assertNotIn('<script>', result['tables'][1])
        self.assertEqual(result['tables'][2].count('<tr>'), 501)  # Header plus 500 rendered changes.
        self.assertIn('/field499', result['tables'][2]); self.assertNotIn('/field500', result['tables'][2])
        self.assertIn('Showing 500 of 501 changes.', result['tables'][2])
        self.assertEqual(result['exported'], {'format': 'OpenHMI-recovery', 'version': 1, **candidate})
        self.assertEqual(result['mediaType'], 'application/json')
        self.assertEqual(result['clicked'], [{'href': 'blob:recovery-contract', 'download': 'openhmi-local-recovery.json'}])
        self.assertEqual(result['delays'], [1000]); self.assertEqual(result['revoked'], ['blob:recovery-contract'])
        self.assertEqual(result['dependencies']['export'], ['frontend/recovery-export.mjs'])
        for paths in result['dependencies'].values():
            for name in ('project-history.jsx', 'security.jsx', 'security-admin.jsx', 'recovery-review-loader.mjs'):
                self.assertFalse(any(path.endswith('/' + name) for path in paths), name)
        for name in ('api.mjs', 'project-history-api.mjs'):
            self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies']['changes']), name)
