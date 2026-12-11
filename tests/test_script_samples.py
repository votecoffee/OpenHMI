"""Declared cached inputs through real HTTP, SQL and spawned Python workers."""

from concurrent.futures import ThreadPoolExecutor
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from openhmi.script_protocol import ActionDefinition, Ready, decode, encode
from openhmi.script_contracts import WorkerStatus
from tests import test_script_runtime as fixture
from tests.test_frontend_contract import frontend
from tests.test_security import PASSWORD, bootstrap


class ScriptSampleTests(unittest.TestCase):
    bind = fixture.ScriptRuntimeTests.bind
    wait_until_entered = fixture.ScriptRuntimeTests.wait_until_entered

    def setUp(self):
        fixture.ScriptRuntimeTests.setUp(self)
        source = self.path.read_text(encoding='utf-8')
        # Use one explicit declaration with a normal tag, UDT/member and missing alias.
        self.path.write_text(source + '''
original_register = register_worker
def snapshot(payload, context):
    return inspect_context(payload, context)
def delayed_snapshot(payload, context):
    wait_for_release(payload, context)
    return payload
def register_worker(registry):
    original_register(registry)
    registry.register_action('snapshot', 'Snapshot', snapshot,
        read_tags=['TankLevel','Machine','Machine.Running','Missing'])
    registry.register_action('delayed_snapshot', 'Delayed snapshot', delayed_snapshot,
        read_tags=['TankLevel'])
''', encoding='utf-8')

    def app(self):
        app = fixture.ScriptRuntimeTests.app(self)
        # Functional/security proof, not a process startup benchmark.
        app.state.application.script_actions.host.startup_timeout = 15
        return app

    def test_declared_inputs_are_detached_typed_and_do_not_read_or_write_transport(self):
        app = self.app()
        bootstrap(app)
        with TestClient(app) as client:
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            project = client.get('/api/project').json()
            project['draft']['tags'].append(dict(name='Machine', type='struct',
                initial={'Running': False, 'Count': 0, 'Name': '工位 001'},
                members={'Running': 'boolean', 'Count': 'integer', 'Name': 'string'}))
            client.put('/api/project/draft', json=dict(expected_revision=project['draft_revision'],
                                                      project=project['draft'])).raise_for_status()
            revision = self.bind(client, 'snapshot')
            driver = app.state.driver
            forged = client.post('/api/actions/snapshot',json={'control_id':'toggle',
                                                              'tag_snapshot':{'MotorRunning':True}})
            self.assertEqual(forged.status_code,422,forged.text)
            self.assertFalse(self.calls.exists())
            with patch.object(driver, 'read', side_effect=AssertionError('No direct read')), \
                    patch.object(driver, 'write', side_effect=AssertionError('No write')):
                result = client.post('/api/controls/toggle/activate', json={'expected_revision': revision})
            self.assertEqual(result.status_code, 200, result.text)
            snapshot = result.json()['result']['payload']['tag_snapshot']
            samples = snapshot['samples']
            self.assertEqual(set(samples), {'TankLevel','Machine','Machine.Running','Missing'})
            self.assertEqual(samples['TankLevel']['value'], 42.0)
            self.assertEqual(samples['Machine']['value'], {'Running':False,'Count':0,'Name':'工位 001'})
            self.assertIs(samples['Machine.Running']['value'], False)
            self.assertEqual(samples['Missing'], dict(value=None,quality='bad',timestamp=None,
                                                     quality_reason='unknown',error='Logical tag is not available'))
            self.assertTrue(snapshot['captured_at'])
            self.assertEqual(result.json()['result']['context']['user'], 'admin')
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'], 'succeeded')
            row = app.state.activity.query()['items'][0]
            self.assertNotIn('工位', str(row))  # sample values are not copied into Activity
            self.assertEqual(set(row['context']['read_tags']), set(samples))
            self.assertEqual(row['context']['snapshot_captured_at'],snapshot['captured_at'])
            status = client.get('/api/python-worker').json()
            WorkerStatus.model_validate(status)
            self.assertEqual(frontend('python_worker',projectInstance=app.state.project_instance,
                                      snapshots=[status])['valid'], [True])
            for invalid in (None, 'TankLevel', ['TankLevel']*2, ['../x'], ['TankLevel\n'],
                            ['TankLevel\u2028'], ['TankLevel\u2029'], ['T'*362],
                            ['T'+str(i) for i in range(33)], [1]):
                changed = {**status, 'actions':[dict(name='read',label='Read',read_tags=invalid)]}
                with self.subTest(invalid=str(invalid)[:40]), self.assertRaises(ValidationError):
                    WorkerStatus.model_validate(changed)
                self.assertEqual(frontend('python_worker',projectInstance=app.state.project_instance,
                                          snapshots=[changed])['valid'], [False])

    def test_each_quality_is_preserved_without_delivering_unusable_cached_values(self):
        app = self.app()
        with TestClient(app) as client:
            self.bind(client, 'snapshot')
            original = app.state.driver.sample_snapshot
            for quality in ('bad','pending','stale'):
                with self.subTest(quality=quality), patch.object(app.state.driver, 'sample_snapshot',
                        side_effect=lambda *args, **kwargs: {**original(), 'Machine':dict(value={'old':123},quality=quality,
                            timestamp=None,age_seconds=12.5,quality_reason='disconnected',error='offline')}):
                    response = client.post('/api/actions/snapshot', json={'control_id':'toggle'})
                self.assertEqual(response.status_code,200,response.text)
                sample = response.json()['result']['payload']['tag_snapshot']['samples']['Machine']
                self.assertEqual(sample,dict(value=None,quality=quality,timestamp=None,age_seconds=12.5,
                                             quality_reason='disconnected',error='offline'))

    def test_permissions_prevent_capture_and_worker_dispatch(self):
        app = self.app()
        bootstrap(app)
        with TestClient(app) as client:
            client.post('/api/security/login', json={'name': 'admin', 'password': PASSWORD}).raise_for_status()
            self.bind(client, 'snapshot', security_groups=['Administrators'])
            client.post('/api/security/logout', json={}).raise_for_status()
            with patch('openhmi.script_actions.capture_samples', side_effect=AssertionError('Denied capture')):
                response = client.post('/api/actions/snapshot',json={'control_id':'toggle'})
            self.assertEqual(response.status_code,401,response.text)
            self.assertFalse(self.calls.exists())

    def test_oversize_input_rejects_before_journal_dispatch_and_keeps_worker_ready(self):
        app = self.app()
        with TestClient(app) as client:
            self.bind(client,'snapshot')
            original = app.state.driver.sample_snapshot
            with patch.object(app.state.driver,'sample_snapshot',side_effect=lambda *args, **kwargs: {
                    **original(), 'Machine':dict(value='x'*250000,quality='good',timestamp=None),
                    'Machine.Running':dict(value='y'*250000,quality='good',timestamp=None)}):
                response = client.post('/api/actions/snapshot',json={'control_id':'toggle'})
            self.assertEqual(response.status_code,413,response.text)
            self.assertEqual(response.headers['X-OpenHMI-Audit-Status'],'rejected')
            self.assertFalse(self.calls.exists())
            self.assertEqual(app.state.application.script_actions.status()['phase'],'ready')
            self.assertNotIn('worker_request_id',app.state.activity.query()['items'][0]['context'])

    def test_snapshot_is_request_time_copy_and_unchanged_after_local_value_changes(self):
        app = self.app()
        with TestClient(app) as client:
            self.bind(client,'delayed_snapshot')
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(client.post,'/api/actions/delayed_snapshot',json={'control_id':'toggle'})
                self.wait_until_entered()
                try:
                    app.state.driver.write('TankLevel',[10.0])
                finally:
                    self.release.touch()
                result=future.result(timeout=5)
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()['result']['tag_snapshot']['samples']['TankLevel']['value'],42.0)
            self.assertEqual(app.state.driver.snapshot()['TankLevel'],10.0)

    def test_apply_during_snapshot_computation_discards_result(self):
        app=self.app()
        with TestClient(app) as client:
            self.bind(client,'delayed_snapshot')
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(client.post,'/api/actions/delayed_snapshot',json={'control_id':'toggle'})
                self.wait_until_entered()
                try:
                    self.bind(client,'delayed_snapshot',label='New applied button')
                finally:
                    self.release.touch()
                result=future.result(timeout=5)
            self.assertEqual(result.status_code,409,result.text)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'],'uncertain')

    def test_documented_example_handles_quality_and_uses_runtime_snapshot(self):
        from examples.worker_hmi import create_worker_app
        app=create_worker_app()
        app.state.driver.factory=lambda *_: self.fail('No PLC access in example')
        with TestClient(app) as client:
            self.bind(client,'describe_tank')
            result=client.post('/api/actions/describe_tank',json={'control_id':'toggle'})
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()['result'],dict(level=42.0,quality='good'))

    def test_recovery_rejects_changed_read_declarations_even_with_same_action_names(self):
        marker = self.root/'changed-declarations'
        source = self.path.read_text(encoding='utf-8').replace(
            "read_tags=['TankLevel'])", f"read_tags=['TankLevel'] if not Path({str(marker)!r}).exists() else ['MotorRunning'])")
        self.path.write_text(source,encoding='utf-8')
        app=self.app()
        with TestClient(app) as client:
            self.bind(client,'crash')
            app.state.application.script_actions.host.backoff=0.001
            self.assertEqual(client.post('/api/actions/crash',json={'control_id':'toggle'}).status_code,503)
            marker.touch()
            time.sleep(0.01)
            status=client.get('/api/python-worker').json()
            result=client.post('/api/python-worker/restart',json=dict(project_instance=status['project_instance'],
                expected_revision=status['active_revision'],expected_attempts=status['attempts']))
            self.assertEqual(result.status_code,503,result.text)
            self.assertEqual(app.state.application.script_actions.status()['phase'],'closed')
            self.assertIn('catalog changed',app.state.application.script_actions.status()['recovery_error'])


class ScriptReadDeclarationTests(unittest.TestCase):
    def test_strict_bounded_read_declarations_round_trip_and_browser_compatibility(self):
        for tags in (['TankLevel','Unit.Member[2]'], []):
            action=ActionDefinition(name='read',label='Read',read_tags=tags)
            ready=Ready(version=1,kind='ready',actions=[action])
            self.assertEqual(decode(encode(ready)),ready)
        for invalid in (['TankLevel']*2,['T'+str(i) for i in range(33)],'TankLevel',[1],[''],['../x'],['T'*362]):
            with self.subTest(invalid=str(invalid)[:50]), self.assertRaises(ValidationError):
                ActionDefinition(name='read',label='Read',read_tags=invalid)
