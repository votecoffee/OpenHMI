"""Actual UUID helper/editor storage behavior without secure-context-only APIs."""
import unittest
from tests.test_frontend_contract import frontend


class BrowserIdentityTests(unittest.TestCase):
    def test_uuid_variant_storage_persistence_and_storage_denial(self):
        actual = frontend('browser_identity')
        self.assertEqual(actual['fixed'], ['00000000-0000-4000-8000-000000000000', 'ffffffff-ffff-4fff-bfff-ffffffffffff'])
        self.assertEqual(actual['first'], actual['second'])
        self.assertEqual(actual['preserved'], 'existing-editor-identity')
        for key in ('first', 'denied'):
            self.assertRegex(actual[key], r'^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$')
        self.assertEqual(actual['unavailable'], 'Browser cryptographic randomness is unavailable')

    def test_recovery_storage_distinguishes_read_denial_without_changing_candidate_format(self):
        actual = frontend('browser_identity')['recovery']
        self.assertEqual(actual['empty'], {'candidate': None, 'available': True})
        self.assertEqual(actual['malformed'], actual['empty'])
        self.assertEqual(actual['denied'], {'candidate': None, 'available': False})
        self.assertIsNone(actual['deniedCompatible'])
        self.assertTrue(actual['valid']['available'])
        self.assertEqual(actual['valid']['candidate'], actual['compatible'])
        self.assertEqual(actual['compatible']['local']['title'], 'Pending')
        self.assertEqual(actual['compatible']['base_revision'], 3)
        self.assertEqual(actual['quota'], 'Storage full')

    def test_recovery_selection_survives_reload_and_rejects_foreign_or_malformed_keys(self):
        actual = frontend('browser_identity')['editorRecovery']
        self.assertEqual(actual['normal'], {'candidate': None, 'available': True, 'key': actual['key']})
        suffix = r':unread:[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$'
        for name in ('first', 'second', 'sessionDenied'):
            self.assertRegex(actual[name]['key'], '^' + actual['key'] + suffix)
            self.assertFalse(actual[name]['available'])
            self.assertIsNone(actual[name]['candidate'])
        self.assertEqual(actual['reloaded']['key'], actual['first']['key'])
        self.assertEqual(actual['reloaded']['candidate']['local']['title'], 'Pending edits')
        self.assertNotEqual(actual['first']['key'], actual['second']['key'])
        self.assertTrue(actual['untouched'])
        self.assertEqual(actual['emptySelected'], {'candidate': None, 'available': True, 'key': actual['second']['key']})
        self.assertEqual(actual['isolated'], [True, True, True])
        self.assertEqual(actual['invalid'], [True, True, True])

    def test_recovery_list_reports_partial_and_enumeration_faults_and_preserves_scope(self):
        actual = frontend('browser_identity')['listing']
        self.assertFalse(actual['partial']['available'])
        self.assertEqual([item['key'].split(':')[-1] for item in actual['partial']['copies']], ['healthy'])
        self.assertTrue(actual['recovered']['available'])
        self.assertEqual([item['key'].split(':')[-1] for item in actual['recovered']['copies']], ['healthy', 'blocked'])
        self.assertEqual(actual['empty'], {'copies': [], 'available': True})
        self.assertEqual(actual['unavailable'], {'copies': [], 'available': False})
        self.assertTrue(actual['scopedReads'])

    def test_recovery_cleanup_preserves_changed_records_and_contains_storage_errors(self):
        actual = frontend('browser_identity')['cleanup']
        self.assertEqual(actual, dict(removed='removed', missing='missing', changed='changed', preserved=True,
                                     malformed='changed', malformedPreserved=True, unavailableRead='unavailable',
                                     unavailableRemove='unavailable', retained=True, retried='removed', attempts=3))
