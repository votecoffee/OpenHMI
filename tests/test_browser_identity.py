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
