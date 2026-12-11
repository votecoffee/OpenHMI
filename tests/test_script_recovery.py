"""Audited recovery against real local workers and actual browser serializers."""

from concurrent.futures import ThreadPoolExecutor
import time
import unittest
from unittest.mock import patch
import sqlite3

from pydantic import ValidationError

from openhmi.script_contracts import WorkerRecoveryRequest, WorkerStatus
from openhmi.security_routes import SecurityChange
from tests.test_frontend_contract import frontend
from tests import test_script_runtime as runtime_fixture
from tests.test_security import PASSWORD, bootstrap
from fastapi.testclient import TestClient


class ScriptRecoveryTests(unittest.TestCase):
    bind = runtime_fixture.ScriptRuntimeTests.bind

    def app(self, **options):
        app = runtime_fixture.ScriptRuntimeTests.app(self, **options)
        # These tests prove permissions/recovery, not process-start performance.
        app.state.application.script_actions.host.startup_timeout = 15
        return app

    def setUp(self):
        runtime_fixture.ScriptRuntimeTests.setUp(self)
        self.starts = self.root / 'starts.txt'
        self.delay = self.root / 'delay'
        self.starting = self.root / 'starting'
        self.allow_start = self.root / 'allow-start'
        prefix = ('from pathlib import Path\nfrom threading import Event\n'
                  f'with Path({str(self.starts)!r}).open("a") as f: f.write("start\\n")\n'
                  f'if Path({str(self.delay)!r}).exists():\n'
                  f'    Path({str(self.starting)!r}).touch()\n'
                  f'    while not Path({str(self.allow_start)!r}).exists(): Event().wait(0.01)\n')
        source = self.path.read_text(encoding='utf-8').replace(
            'def crash(payload, context):\n    os._exit(23)',
            f'def crash(payload, context):\n    with Path({str(self.starts)!r}).open("a") as f: f.write("call\\n")\n    os._exit(23)')
        self.path.write_text(prefix + source, encoding='utf-8')

    def fault(self, client, app):
        self.assertEqual(app.state.application.script_actions.status()['phase'], 'ready',
                         app.state.application.script_actions.status())
        app.state.application.script_actions.host.backoff = 0.001
        self.bind(client, 'crash')
        response = client.post('/api/actions/crash', json={'control_id': 'toggle'})
        self.assertEqual(response.status_code, 503)
        deadline = time.monotonic() + 3
        while True:
            status = client.get('/api/python-worker').json()
            WorkerStatus.model_validate(status)
            if status['retry_after_seconds'] == 0:
                return status
            if time.monotonic() >= deadline:
                self.fail('Worker backoff did not expire')
            time.sleep(0.01)

    def body(self, status, **changes):
        return dict(project_instance=status['project_instance'], expected_revision=status['active_revision'],
                    expected_attempts=status['attempts'], **changes)

    def test_real_browser_payload_recovers_once_and_preserves_uncertain_action(self):
        app = self.app()
        bootstrap(app)
        with TestClient(app) as client:
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            before = self.fault(client, app)
            self.assertTrue(before['can_restart'])
            predicted = {**before, 'phase': 'ready', 'can_restart': False, 'attempts': 2,
                         'remaining_attempts': before['remaining_attempts'] - 1}
            contract = frontend('python_worker', projectInstance=app.state.project_instance,
                                recoveries=[{'snapshot': before, 'reason': '设备 recovery'}], replies=[{'data': predicted}])
            call, = contract['calls']
            WorkerRecoveryRequest.model_validate(call['body'])
            self.assertEqual(call['method'], 'POST')
            response = client.post(call['path'], json=call['body'], headers=call['headers'])
            response.raise_for_status()
            after = response.json()
            WorkerStatus.model_validate(after)
            actual = frontend('python_worker', projectInstance=app.state.project_instance, snapshots=[after],
                              readCount=1, replies=[{'data': after}])
            self.assertEqual(actual['valid'], [True])
            self.assertEqual(actual['results'][0]['data']['attempts'], 2)
            self.assertEqual(self.starts.read_text().splitlines(), ['start', 'call', 'start'])
            rows = app.state.activity.query()['items']
            self.assertEqual(rows[0]['operation'], 'python_worker_restart')
            self.assertEqual(rows[0]['actor'], 'admin')
            self.assertEqual(rows[0]['status'], 'succeeded')
            self.assertEqual(rows[0]['outcome']['verification'], 'worker_ready')
            self.assertEqual(rows[1]['status'], 'uncertain')
            self.assertEqual(rows[0]['context']['reason'], '设备 recovery')
            self.assertEqual(client.post('/api/python-worker/restart', json=call['body']).status_code, 409)
            self.assertEqual(self.starts.read_text().splitlines().count('start'), 2)

    def test_permissions_and_stale_project_revision_or_attempt_prevent_spawn(self):
        app = self.app()
        bootstrap(app)
        security = app.state.security
        security.change(SecurityChange(operation='user', expected_version=security.snapshot()['version'],
                                        name='operator', groups=['Operators'], password=PASSWORD,
                                        reason='Synthetic recovery fixture'), 'test-console')
        with TestClient(app) as client:
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            status = self.fault(client, app)
            body = self.body(status)
            for changes in [dict(project_instance='0' * 32), dict(expected_revision=status['active_revision'] + 1),
                            dict(expected_attempts=0)]:
                response = client.post('/api/python-worker/restart', json={**body, **changes})
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.headers['X-OpenHMI-Audit-Status'], 'rejected')
            client.post('/api/security/login', json={'name': 'operator', 'password': PASSWORD}).raise_for_status()
            denied = client.post('/api/python-worker/restart', json=body)
            self.assertEqual(denied.status_code, 403)
            self.assertEqual(denied.headers['X-OpenHMI-Audit-Status'], 'denied')
            self.assertEqual(self.starts.read_text().splitlines(), ['start', 'call'])
            self.assertEqual(app.state.application.script_actions.status()['attempts'], 1)

    def test_changed_source_is_rejected_without_hot_reload_or_budget_consumption(self):
        app = self.app()
        with TestClient(app) as client:
            status = self.fault(client, app)
            self.path.write_text(self.path.read_text(encoding='utf-8') + '\n# edited source\n', encoding='utf-8')
            result = client.post('/api/python-worker/restart', json=self.body(status))
            self.assertEqual(result.status_code, 409)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'rejected')
            fresh = client.get('/api/python-worker').json()
            self.assertFalse(fresh['can_restart'])
            self.assertIsNotNone(fresh['recovery_error'])
            self.assertEqual(fresh['attempts'], 1)
            self.assertEqual(self.starts.read_text().splitlines(), ['start', 'call'])

    def test_budget_backoff_and_healthy_state_are_authoritative(self):
        for mode in ('healthy', 'backoff', 'budget'):
            with self.subTest(mode=mode):
                app = self.app()
                with TestClient(app) as client:
                    if mode == 'healthy':
                        status = client.get('/api/python-worker').json()
                        self.assertEqual(status['phase'], 'ready', status)
                    else:
                        status = self.fault(client, app)
                        host = app.state.application.script_actions.host
                        if mode == 'budget':
                            host.restart_limit = 0
                        else:
                            host._update(retry_at=time.monotonic() + 30)
                    result = client.post('/api/python-worker/restart', json=self.body(status))
                    self.assertEqual(result.status_code, 409)
                    self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'rejected')
                    self.assertEqual(app.state.application.script_actions.status()['attempts'], 1)

    def test_recovery_does_not_hold_apply_lock_or_accept_stale_completion(self):
        app = self.app()
        with TestClient(app) as client:
            status = self.fault(client, app)
            self.delay.touch()
            app.state.application.script_actions.host.startup_timeout = 10
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(client.post, '/api/python-worker/restart', json=self.body(status))
                deadline = time.monotonic() + 5
                while not self.starting.exists():
                    if time.monotonic() >= deadline:
                        self.fail('Controlled recovery did not start')
                    time.sleep(0.01)
                try:
                    self.assertEqual(client.get('/api/tags').status_code, 200)
                    self.assertEqual(client.post('/api/python-worker/restart', json=self.body(status)).status_code, 409)
                    blocked = client.post('/api/actions/crash', json={'control_id': 'toggle'})
                    self.assertEqual(blocked.status_code, 409)
                    self.assertEqual(blocked.headers['X-OpenHMI-Audit-Status'], 'rejected')
                    self.bind(client, 'crash', label='Changed during worker recovery')
                finally:
                    self.allow_start.touch()
                result = future.result(timeout=5)
            self.assertEqual(result.status_code, 409)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'uncertain')
            self.assertEqual(client.get('/api/python-worker').json()['phase'], 'ready')
            self.assertEqual(self.starts.read_text().splitlines(), ['start', 'call', 'start'])

    def test_journal_failure_rejects_spawn_and_restores_attempt_snapshot(self):
        app = self.app()
        with TestClient(app) as client:
            status = self.fault(client, app)
            with patch.object(app.state.activity, 'mark_dispatch', side_effect=sqlite3.OperationalError('Controlled failure')):
                result = client.post('/api/python-worker/restart', json=self.body(status))
            self.assertEqual(result.status_code, 503)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'rejected')
            fresh = client.get('/api/python-worker').json()
            self.assertEqual((fresh['phase'], fresh['attempts']), ('fault', 1))
            self.assertEqual(self.starts.read_text().splitlines(), ['start', 'call'])

    def test_recovery_rejects_catalog_change_even_with_unchanged_source(self):
        flag = self.root / 'change-catalog'
        source = self.path.read_text(encoding='utf-8').replace(
            "for name in ('inspect_context', 'wait_for_release', 'crash', 'fake_write'):",
            f"for name in (() if Path({str(flag)!r}).exists() else ('inspect_context', 'wait_for_release', 'crash', 'fake_write')):")
        self.path.write_text(source, encoding='utf-8')
        app = self.app()
        with TestClient(app) as client:
            status = self.fault(client, app)
            flag.touch()
            result = client.post('/api/python-worker/restart', json=self.body(status))
            self.assertEqual(result.status_code, 503)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'uncertain')
            fresh = client.get('/api/python-worker').json()
            self.assertEqual(fresh['phase'], 'closed')
            self.assertFalse(fresh['can_restart'])
            self.assertIsNotNone(fresh['recovery_error'])
            self.assertEqual(fresh['catalog'], status['catalog'])

    def test_python_and_browser_reject_malformed_status_and_never_retry_failed_mutation(self):
        app = self.app()
        with TestClient(app) as client:
            status = self.fault(client, app)
            invalid = [None, {}, {**status, 'attempts': True}, {**status, 'remaining_attempts': 20},
                       {**status, 'source_sha256': 'bad'}, {**status, 'retry_after_seconds': -1},
                       {**status, 'phase': 'ready'}, {**status, 'catalog': [None]},
                       {**status, 'active_revision': 0}, {**status, 'error': 3}]
            for candidate in invalid:
                with self.assertRaises(ValidationError):
                    WorkerStatus.model_validate(candidate)
            result = frontend('python_worker', snapshots=[status, *invalid], projectInstance=app.state.project_instance,
                              recoveries=[{'snapshot': status}], replies=[{'status': 503, 'data': {'detail': 'uncertain'},
                                'headers': {'X-OpenHMI-Operation-ID': 'a' * 32, 'X-OpenHMI-Audit-Status': 'uncertain'}}])
            self.assertEqual(result['valid'], [True] + [False] * len(invalid))
            self.assertEqual(len(result['calls']), 1)
            self.assertEqual(result['results'][0]['operation_id'], 'a' * 32)
            self.assertEqual(result['results'][0]['audit_status'], 'uncertain')
            bad = client.post('/api/python-worker/restart', json={**self.body(status), 'source_path': 'untrusted.py'})
            self.assertEqual(bad.status_code, 422)


if __name__ == '__main__':
    unittest.main()
