"""Focused browser security modules tested with actual SQL-backed session payloads."""
import unittest

from tests.test_frontend_contract import frontend
from tests.test_security import PASSWORD
from tests import test_security_session_contract as session_fixtures


class SecurityModulesContractTests(unittest.TestCase):
    service = session_fixtures.SecuritySessionContractTests.service
    change = session_fixtures.SecuritySessionContractTests.change

    def test_actual_sessions_access_context_aliases_and_api_free_controls(self):
        security, client = self.service()
        with client:
            unsecured = client.get('/api/security/session').json()
            self.change(security, 'user', name='admin', groups=['Administrators'], password=PASSWORD)
            guest = client.get('/api/security/session').json()
            self.change(security, 'group', name='Writers', permissions=['runtime.write'], color='#123456')
            self.change(security, 'user', name='writer', groups=['Writers'], password=PASSWORD)
            self.change(security, 'group', name='Inspectors', permissions=['security.manage'], color='#654321')
            self.change(security, 'user', name='inspector', groups=['Inspectors'], password=PASSWORD)
            def session(name):
                response = client.post('/api/security/login', json={'name': name, 'password': PASSWORD})
                self.assertEqual(response.status_code, 200, response.text)
                return client.get('/api/security/session').json()
            writer, admin, inspector = session('writer'), session('admin'), session('inspector')
        rows = [(None, 'runtime.write', [], False, False),
                (unsecured, 'runtime.write', [], True, True),
                (unsecured, 'runtime.write', ['Writers'], False, True),
                (guest, 'runtime.write', [], False, False),
                (writer, 'runtime.write', ['Writers'], True, True),
                (writer, 'runtime.write', ['Missing'], False, True),
                (writer, 'project.edit', [], False, False),
                (admin, 'runtime.write', ['Missing'], True, True),
                (inspector, 'runtime.write', ['Writers'], False, True)]
        result = frontend('security_modules', sessions=[None, unsecured, guest, writer, admin], cases=[
            dict(session=session, permission=permission, groups=groups) for session, permission, groups, *_ in rows])
        self.assertTrue(result['compatible'])
        self.assertEqual(result['events'], ['openhmi-login', 'openhmi-login'])
        self.assertEqual(result['access'], [{'allowed': allow, 'inspect': inspect} for *_, allow, inspect in rows])
        self.assertEqual(result['canonical'], result['legacy'])
        self.assertTrue(all(item['same'] for item in result['canonical']))
        self.assertIn('Login status unavailable', result['canonical'][0]['html'])
        self.assertIn('Unsecured simulation', result['canonical'][1]['html'])
        self.assertIn('writer', result['canonical'][3]['html'])
        self.assertIn('--security-color:#123456', result['canonical'][3]['html'])
        self.assertIn('Locked: Protected control', result['canonical'][3]['html'])
        for owner in ('access', 'controls', 'mode'):
            for name in ('security.jsx', 'security-login.jsx', 'security-admin.jsx', 'security-admin-api.mjs', 'publication-station.jsx'):
                self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies'][owner]), (owner, name))
        for name in ('api.mjs', 'runtime-api.mjs', 'identity-api.mjs'):
            self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies']['controls']), name)
        self.assertEqual(result['dependencies']['access'], ['frontend/security-access.mjs'])
