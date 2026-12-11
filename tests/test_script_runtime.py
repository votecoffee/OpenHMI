"""Source API worker integration with real SQL/security, spawn and HTTP routes."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import time
import sqlite3
import unittest
from unittest.mock import patch
from unittest.mock import Mock

from fastapi.testclient import TestClient

from openhmi.server import create_app
from openhmi.screens import expanded_controls
from openhmi.security_routes import SecurityChange
from tests.test_security import PASSWORD, bootstrap


HANDLERS = '''
from pathlib import Path
from threading import Event
import os

def inspect_context(payload, context):
    Path({calls!r}).write_text('called', encoding='utf-8')
    return {{'payload': payload, 'context': context}}

def wait_for_release(payload, context):
    Path({entered!r}).write_text('entered', encoding='utf-8')
    while not Path({release!r}).exists():
        Event().wait(0.01)
    return context

def crash(payload, context):
    os._exit(23)

def fake_write(payload, context):
    return {{'write': {{'tag': 'MotorRunning', 'value': False}}}}

def register_worker(registry):
    for name in ('inspect_context', 'wait_for_release', 'crash', 'fake_write'):
        registry.register_action(name, name, globals()[name])
'''


class ScriptRuntimeTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / 'worker.py'
        self.calls, self.entered, self.release = [self.root / name for name in ('called', 'entered', 'release')]
        self.path.write_text(HANDLERS.format(calls=str(self.calls), entered=str(self.entered),
                                            release=str(self.release)), encoding='utf-8')

    def app(self, **options):
        app = create_app(worker_handlers=self.path, **options)
        app.state.driver.factory = lambda *_: self.fail('No PLC access in worker integration tests')
        return app

    def bind(self, client, action='inspect_context', **changes):
        snapshot = client.get('/api/project').json()
        project = snapshot['draft']
        button = next(control for control in project['controls'] if control['id'] == 'toggle')
        button.update(action=action, **changes)
        revision = snapshot['draft_revision']
        saved = client.put('/api/project/draft', json={'expected_revision': revision, 'project': project})
        saved.raise_for_status()
        applied = client.post('/api/project/apply', json={'expected_revision': saved.json()['draft_revision']})
        applied.raise_for_status()
        return applied.json()['active_revision']

    def wait_until_entered(self):
        deadline = time.monotonic() + 5
        while not self.entered.exists():
            if time.monotonic() >= deadline:
                self.fail('Worker did not enter controlled handler')
            time.sleep(0.01)

    def test_opt_in_catalog_authenticated_context_and_durable_success(self):
        app = self.app()
        bootstrap(app)
        scripts = app.state.application.script_actions
        with TestClient(app) as client:
            self.assertEqual(client.get('/api/python-worker').status_code, 401)
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            self.assertIn('inspect_context', {item['name'] for item in client.get('/api/catalog').json()['actions']})
            revision = self.bind(client)
            result = client.post('/api/controls/toggle/activate', json={'expected_revision': revision})
            self.assertEqual(result.status_code, 200, result.text)
            result.raise_for_status()
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'succeeded')
            value = result.json()['result']
            self.assertEqual(value['context'], dict(project_instance=app.state.project_instance,
                                                   active_revision=revision, user='admin', groups=['Administrators']))
            self.assertEqual(value['payload']['control_ids'], ['toggle'])
            row = app.state.activity.query()['items'][0]
            self.assertEqual(row['actor'], 'admin')
            self.assertEqual(row['outcome']['verification'], 'worker_returned')
            self.assertEqual(value['payload']['operation_id'], row['operation_id'])
            self.assertEqual(len(row['context']['worker_request_id']), 32)
            self.assertEqual(client.get('/api/python-worker').json()['phase'], 'ready')
        self.assertEqual(scripts.status()['phase'], 'closed')
        self.assertIsNone(scripts.host._process)

    def test_binding_security_conditions_and_revision_prevent_dispatch(self):
        app = self.app()
        bootstrap(app)
        with TestClient(app) as client:
            self.assertEqual(client.post('/api/actions/inspect_context', json={}).status_code, 404)
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            revision = self.bind(client)
            stale_project = client.post('/api/actions/inspect_context', json={'control_id': 'toggle'},
                                        headers={'X-OpenHMI-Project': '0' * 32})
            self.assertEqual(stale_project.status_code, 409)
            self.assertFalse(self.calls.exists())
            self.assertEqual(client.post('/api/controls/toggle/activate',
                                         json={'expected_revision': revision - 1}).status_code, 409)
            self.assertFalse(self.calls.exists())
            client.post('/api/security/logout').raise_for_status()
            self.assertEqual(client.post('/api/actions/inspect_context', json={'control_id': 'toggle'}).status_code, 401)
            self.assertFalse(self.calls.exists())
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            self.bind(client, enabled_tag='ProcessAlarm')
            self.assertFalse(app.state.driver.snapshot()['ProcessAlarm'])
            self.assertEqual(client.post('/api/actions/inspect_context', json={}).status_code, 423)
            self.assertFalse(self.calls.exists())
            self.assertEqual(app.state.activity.query()['items'][0]['phase'], 'prepared')

    def test_worker_results_cannot_request_tag_writes(self):
        app = self.app()
        with TestClient(app) as client:
            revision = self.bind(client, 'fake_write')
            with patch.object(app.state.driver, 'write', wraps=app.state.driver.write) as write:
                result = client.post('/api/controls/toggle/activate', json={'expected_revision': revision})
                result.raise_for_status()
                self.assertEqual(result.json()['result']['write']['tag'], 'MotorRunning')
                write.assert_not_called()
            self.assertTrue(app.state.driver.snapshot()['MotorRunning'])

    def test_group_restriction_and_diagnostics_permission_remain_parent_owned(self):
        app = self.app()
        bootstrap(app)
        security = app.state.security
        for operation, fields in [('group', dict(name='Maintenance', permissions=['runtime.operate'])),
                                  ('user', dict(name='operator', groups=['Operators'], password=PASSWORD))]:
            security.change(SecurityChange(operation=operation, expected_version=security.snapshot()['version'],
                                           reason='Synthetic worker fixture', **fields), 'test-console')
        with TestClient(app) as client:
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            self.bind(client, security_groups=['Maintenance'])
            client.post('/api/security/login', json={'name': 'operator', 'password': PASSWORD}).raise_for_status()
            result = client.post('/api/actions/inspect_context', json={})
            self.assertEqual(result.status_code, 403)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'denied')
            self.assertFalse(self.calls.exists())
            self.assertEqual(client.get('/api/python-worker').status_code, 403)

    def test_journal_dispatch_failure_never_executes_or_faults_worker(self):
        app = self.app()
        with TestClient(app) as client:
            self.bind(client)
            with patch.object(app.state.activity, 'mark_dispatch', side_effect=sqlite3.OperationalError('offline fixture')):
                result = client.post('/api/actions/inspect_context', json={'control_id': 'toggle'})
            self.assertEqual(result.status_code, 503)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'rejected')
            self.assertFalse(self.calls.exists())
            self.assertEqual(app.state.application.script_actions.status()['phase'], 'ready')
            client.post('/api/actions/inspect_context', json={'control_id': 'toggle'}).raise_for_status()

    def test_hung_worker_does_not_hold_apply_lock_and_stale_result_is_discarded(self):
        app = self.app(worker_timeout=5)
        with TestClient(app) as client:
            revision = self.bind(client, 'wait_for_release')
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(client.post, '/api/controls/toggle/activate',
                                     json={'expected_revision': revision})
                self.wait_until_entered()
                try:
                    self.assertEqual(client.get('/api/python-worker').json()['phase'], 'busy')
                    self.assertEqual(client.get('/api/tags').status_code, 200)
                    busy = client.post('/api/actions/wait_for_release', json={'control_id': 'toggle'})
                    self.assertEqual(busy.status_code, 409)
                    self.assertEqual(busy.headers['X-OpenHMI-Audit-Status'], 'rejected')
                    updated = self.bind(client, 'wait_for_release', label='Changed while worker is running')
                    self.assertNotEqual(updated, revision)
                finally:
                    self.release.touch()
                result = future.result(timeout=5)
            self.assertEqual(result.status_code, 409)
            self.assertNotIn('result', result.json())
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'uncertain')
            self.assertEqual(app.state.application.script_actions.status()['phase'], 'ready')

    def test_logout_during_call_discards_result_and_keeps_actor_evidence(self):
        app = self.app(worker_timeout=5)
        bootstrap(app)
        with TestClient(app) as client:
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            self.bind(client, 'wait_for_release')
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(client.post, '/api/actions/wait_for_release', json={'control_id': 'toggle'})
                self.wait_until_entered()
                try:
                    client.post('/api/security/logout').raise_for_status()
                finally:
                    self.release.touch()
                result = future.result(timeout=5)
            self.assertEqual(result.status_code, 401)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'uncertain')
            self.assertEqual(app.state.activity.query()['items'][0]['actor'], 'admin')

    def test_crash_is_uncertain_and_other_actions_remain_available(self):
        app = self.app()
        with TestClient(app) as client:
            revision = self.bind(client, 'crash')
            result = client.post('/api/controls/toggle/activate', json={'expected_revision': revision})
            self.assertEqual(result.status_code, 503)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'uncertain')
            self.assertEqual(client.get('/api/python-worker').json()['phase'], 'fault')
            repeat = client.post('/api/actions/crash', json={'control_id': 'toggle'})
            self.assertEqual(repeat.status_code, 503)
            self.assertEqual(repeat.headers['X-OpenHMI-Audit-Status'], 'rejected')
            self.bind(client, 'toggle_motor')
            client.post('/api/actions/toggle_motor', json={}).raise_for_status()
            self.assertFalse(app.state.driver.snapshot()['MotorRunning'])

    def test_startup_failure_and_name_collision_do_not_prevent_hmi_startup(self):
        for source in ['raise ValueError("private init text")',
                       'def register_worker(r):\n    r.register_action("toggle_motor", "Conflict", lambda p,c: None)']:
            with self.subTest(source=source[:25]):
                self.path.write_text(source, encoding='utf-8')
                app = self.app()
                with self.assertLogs(level='ERROR'), TestClient(app) as client:
                    status = client.get('/api/python-worker').json()
                    self.assertIsNotNone(status['startup_error'])
                    self.assertNotIn('private', str(status))
                    self.assertEqual(client.get('/api/tags').status_code, 200)
                    client.post('/api/actions/toggle_motor', json={}).raise_for_status()
                    self.assertIsNone(app.state.application.script_actions.host._process)

    def test_hold_omits_worker_execution_and_status_route(self):
        marker = self.root / 'startup'
        self.path.write_text(f'from pathlib import Path\nPath({str(marker)!r}).touch()\n', encoding='utf-8')
        app = self.app(hold_connections=True)
        with TestClient(app) as client:
            self.assertEqual(client.get('/api/python-worker').status_code, 404)
            self.assertFalse(marker.exists())
            self.assertIsNone(app.state.application.script_actions)

    def test_lifespan_failure_after_script_start_closes_worker_and_preserves_cause(self):
        app = self.app()
        scripts = app.state.application.script_actions
        failure = RuntimeError('Controlled runtime worker startup failure')
        app.state.runtime_workers.running = Mock(side_effect=failure)
        with self.assertRaises(RuntimeError) as caught, TestClient(app):
            self.fail('Failed lifespan cannot serve requests')
        self.assertIs(caught.exception, failure)
        self.assertEqual(scripts.status()['phase'], 'closed')
        self.assertEqual(scripts.status()['attempts'], 1)
        self.assertIsNone(scripts.host._process)

    def test_documented_source_example_exposes_and_dispatches_action(self):
        from examples.worker_hmi import create_worker_app
        app = create_worker_app()
        app.state.driver.factory = lambda *_: self.fail('Example must not contact a PLC')
        with TestClient(app) as client:
            revision = self.bind(client, 'describe_operator')
            result = client.post('/api/controls/toggle/activate', json={'expected_revision': revision})
            result.raise_for_status()
            self.assertEqual(result.json()['result'], dict(operator=None, revision=revision, controls=['toggle']))

    def test_busy_project_rejects_worker_action_with_bounded_wait_and_no_dispatch(self):
        app = self.app()
        held, release = Event(), Event()
        def hold_project():
            with app.state.commands.lock:
                held.set()
                release.wait(5)
        with TestClient(app) as client:
            self.bind(client)
            with ThreadPoolExecutor(max_workers=1) as pool:
                owner = pool.submit(hold_project)
                self.assertTrue(held.wait(3))
                try:
                    result = client.post('/api/actions/inspect_context', json={'control_id': 'toggle'})
                    self.assertEqual(result.status_code, 409)
                    self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'rejected')
                    self.assertFalse(self.calls.exists())
                    self.assertEqual(app.state.application.script_actions.status()['phase'], 'ready')
                finally:
                    release.set()
                owner.result(timeout=3)

    def test_concurrent_control_rebind_rejection_is_journaled_without_dispatch(self):
        from openhmi import control_routes
        app = self.app()
        with TestClient(app) as client:
            old = expanded_controls(app.state.store.snapshot()['active'])
            revision = self.bind(client)
            new = expanded_controls(app.state.store.snapshot()['active'])
            # Outer dispatch selection sees the old binding; locked selection
            # sees the worker binding. Do not run the worker under that outer lock.
            with patch.object(control_routes, 'expanded_controls', side_effect=[old, new]):
                result = client.post('/api/controls/toggle/activate', json={'expected_revision': revision})
            self.assertEqual(result.status_code, 409)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'rejected')
            self.assertEqual(app.state.activity.query()['items'][0]['phase'], 'prepared')
            self.assertFalse(self.calls.exists())


if __name__ == '__main__':
    unittest.main()
