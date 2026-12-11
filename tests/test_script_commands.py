"""Worker proposals reach the real parent SQL/command path; no PLC transport."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from openhmi.script_protocol import ActionDefinition, CommandProposal, CommandResult, decode, encode
from openhmi.script_contracts import WorkerStatus
from openhmi.security_routes import SecurityChange
from tests import test_script_runtime as fixture
from tests.test_commands import command_project, install
from tests.test_frontend_contract import frontend
from tests.test_security import PASSWORD, bootstrap


class WorkerCommandTests(unittest.TestCase):
    bind = fixture.ScriptRuntimeTests.bind
    wait_until_entered = fixture.ScriptRuntimeTests.wait_until_entered

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root/'worker.py'
        self.calls, self.entered, self.release = [self.root/name for name in ('calls','entered','release')]
        self.database = self.root/'Fixture.openhmi.sqlite3'
        self.path.write_text(f'''
from pathlib import Path
from threading import Event
import os
from openhmi.script_worker import propose_command
CALLS=Path({str(self.calls)!r})
def request(payload,context):
    with CALLS.open('a') as f: f.write('request\\n')
    return propose_command('cycle', {{'decision':'requested'}})
def delayed(payload,context):
    Path({str(self.entered)!r}).touch()
    while not Path({str(self.release)!r}).exists(): Event().wait(0.01)
    return request(payload,context)
def plain(payload,context):
    return {{'command':'cycle','kind':'command_result','write':{{'tag':'MotorRunning','value':False}}}}
def undeclared(payload,context):
    return propose_command('cycle')
def missing(payload,context):
    return propose_command('absent')
def crash(payload,context):
    os._exit(23)
def register_worker(r):
    r.register_action('request_cycle','Request cycle',request,commands=['cycle'])
    r.register_action('delayed_cycle','Delayed cycle',delayed,commands=['cycle'])
    r.register_action('plain_json','Plain data',plain)
    r.register_action('undeclared_cycle','Undeclared',undeclared)
    r.register_action('missing_command','Missing',missing,commands=['absent'])
    r.register_action('crash','Crash',crash)
''',encoding='utf-8')

    def app(self):
        app=fixture.ScriptRuntimeTests.app(self,project_path=self.database)
        # Also close a fixture that fails during setup before entering lifespan.
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        self.addCleanup(app.state.application.script_actions.close)
        app.state.application.script_actions.host.startup_timeout=15
        return app

    def configure(self,client,action='request_cycle',**changes):
        install(client,command_project(client.get('/api/project').json()['draft']))
        return self.bind(client,action,**changes)

    def invoke(self,client,action='request_cycle'):
        return client.post('/api/actions/'+action,json={'control_id':'toggle'})

    def test_declared_proposal_uses_command_transaction_journal_and_browser_schema(self):
        app=self.app()
        with TestClient(app) as client:
            revision=self.configure(client)
            with patch.object(app.state.driver,'write_command_request',wraps=app.state.driver.write_command_request) as send:
                result=client.post('/api/controls/toggle/activate',json={'expected_revision':revision})
            self.assertEqual(result.status_code,200,result.text)
            transaction=result.json()['transaction']
            self.assertEqual((transaction['command_id'],transaction['sequence'],transaction['state']),('cycle',1,'requested'))
            self.assertEqual(result.json()['result'],{'decision':'requested'})
            send.assert_called_once_with('cycle',1)
            row=app.state.activity.query()['items'][0]
            self.assertEqual(row['operation'],'python_action')
            self.assertEqual(row['operation_id'],transaction['operation_id'])
            self.assertEqual(result.headers['X-OpenHMI-Operation-ID'],transaction['operation_id'])
            self.assertTrue(row['outcome']['worker_result_received'])
            self.assertEqual(row['outcome']['verification'],'request_tag_readback')
            self.assertFalse(row['outcome']['equipment_complete'])
            self.assertEqual(row['context']['transaction_id'],transaction['id'])
            self.assertEqual(len(row['context']['worker_request_id']),32)
            self.assertEqual(frontend('command_responses',records=[transaction],pages=[])['records'],[True])
            self.assertEqual(frontend('command_activations',replies=[
                {'data':result.json()}, {'data':result.json(),'expectedCommand':'cycle'},
                {'data':result.json(),'expectedCommand':'other'}, {'data':{'ok':True}},
                {'data':{'ok':True},'expectedCommand':'cycle'}, {'data':{'transaction':None}},
                {'data':{'transaction':{'id':1}}}, {'data':None}]),
                [True,True,False,True,False,False,False,False])
            status=client.get('/api/python-worker').json()
            WorkerStatus.model_validate(status)
            self.assertEqual(frontend('python_worker',projectInstance=app.state.project_instance,
                                      snapshots=[status])['valid'],[True])
            for invalid in (None,'cycle',['cycle']*2,['../x'],['cycle\n'],['cycle\u2028'],['cycle\u2029'],
                            [1],['a'*61],['a'+str(n) for n in range(17)]):
                changed={**status,'actions':[dict(name='action',label='Action',commands=invalid)]}
                with self.subTest(invalid=str(invalid)[:40]),self.assertRaises(ValidationError):
                    WorkerStatus.model_validate(changed)
                self.assertEqual(frontend('python_worker',projectInstance=app.state.project_instance,
                                          snapshots=[changed])['valid'],[False])

    def test_plain_json_and_undeclared_or_missing_commands_never_write(self):
        app=self.app()
        with TestClient(app) as client:
            self.configure(client,'plain_json')
            with patch.object(app.state.driver,'write_command_request',wraps=app.state.driver.write_command_request) as send:
                plain=self.invoke(client,'plain_json')
                self.assertEqual(plain.status_code,200,plain.text)
                self.assertNotIn('transaction',plain.json())
                for action,expected in [('undeclared_cycle',503),('missing_command',409)]:
                    self.bind(client,action)
                    result=self.invoke(client,action)
                    self.assertEqual(result.status_code,expected,result.text)
                send.assert_not_called()
            self.assertEqual(app.state.commands.recent()['items'],[])
            self.assertEqual(app.state.application.script_actions.status()['phase'],'ready')

    def test_command_groups_are_checked_by_parent_after_computation(self):
        app=self.app()
        bootstrap(app)
        security=app.state.security
        security.change(SecurityChange(operation='user',expected_version=security.snapshot()['version'],
                        name='operator',groups=['Operators'],password=PASSWORD,
                        reason='Synthetic command operator'),'test-console')
        with TestClient(app) as client:
            client.post('/api/security/login',json={'name':'admin','password':PASSWORD}).raise_for_status()
            project=command_project(client.get('/api/project').json()['draft'])
            project['commands'][0]['security_groups']=['Administrators']
            install(client,project)
            self.bind(client,'request_cycle')
            client.post('/api/security/login',json={'name':'operator','password':PASSWORD}).raise_for_status()
            with patch.object(app.state.driver,'write_command_request') as send:
                result=self.invoke(client)
            self.assertEqual(result.status_code,403,result.text)
            self.assertEqual(result.headers['X-OpenHMI-Audit-Status'],'uncertain')
            self.assertEqual(self.calls.read_text().splitlines(),['request'])
            send.assert_not_called()
            self.assertEqual(app.state.commands.recent()['items'],[])

    def test_permit_and_quality_refusal_preserve_command_rules(self):
        app=self.app()
        with TestClient(app) as client:
            self.configure(client)
            app.state.driver._tags['CycleCommand']['Permit']=False
            with patch.object(app.state.driver,'write_command_request') as send:
                result=self.invoke(client)
                self.assertEqual(result.status_code,423,result.text)
                app.state.driver._tags['CycleCommand']['Permit']=True
                original=app.state.driver.sample_snapshot
                with patch.object(app.state.driver,'sample_snapshot',side_effect=lambda *a,**k: {
                    **original(*a,**k),'CycleCommand':dict(value=None,quality='stale',timestamp=None)}):
                    result=self.invoke(client)
                self.assertEqual(result.status_code,409,result.text)
                send.assert_not_called()
            self.assertEqual(app.state.commands.recent()['items'],[])

    def test_apply_or_disabled_button_during_computation_prevents_command(self):
        for change in ('revision','enabled'):
            with self.subTest(change=change):
                self.database=self.root/(change+'.sqlite3')
                app=self.app()
                with TestClient(app) as client:
                    self.configure(client,'delayed_cycle',enabled_tag='MotorRunning')
                    with ThreadPoolExecutor(max_workers=1) as pool,patch.object(app.state.driver,'write_command_request') as send:
                        future=pool.submit(self.invoke,client,'delayed_cycle')
                        self.wait_until_entered()
                        try:
                            if change=='revision':
                                self.bind(client,'delayed_cycle',label='Changed')
                            else:
                                app.state.driver._tags['MotorRunning']=False
                        finally:
                            self.release.touch()
                        result=future.result(timeout=5)
                        self.assertEqual(result.status_code,409 if change=='revision' else 423,result.text)
                        send.assert_not_called()
                    self.assertEqual(app.state.commands.recent()['items'],[])
                self.release.unlink()
                self.entered.unlink()

    def test_logout_during_computation_prevents_command(self):
        app=self.app()
        bootstrap(app)
        with TestClient(app) as client:
            client.post('/api/security/login',json={'name':'admin','password':PASSWORD}).raise_for_status()
            self.configure(client,'delayed_cycle')
            with ThreadPoolExecutor(max_workers=1) as pool,patch.object(app.state.driver,'write_command_request') as send:
                future=pool.submit(self.invoke,client,'delayed_cycle')
                self.wait_until_entered()
                try:
                    client.post('/api/security/logout',json={}).raise_for_status()
                finally:
                    self.release.touch()
                result=future.result(timeout=5)
                self.assertEqual(result.status_code,401,result.text)
                send.assert_not_called()
            self.assertEqual(app.state.commands.recent()['items'],[])

    def test_command_journal_failure_interrupts_transaction_without_request_write(self):
        app=self.app()
        with TestClient(app) as client:
            self.configure(client)
            mark=app.state.activity.mark_dispatch
            def journal(identifier,context):
                if 'command' in context:
                    raise sqlite3.OperationalError('Synthetic command dispatch failure')
                return mark(identifier,context)
            with patch.object(app.state.activity,'mark_dispatch',side_effect=journal),patch.object(app.state.driver,'write_command_request') as send:
                result=self.invoke(client)
            self.assertEqual(result.status_code,503,result.text)
            send.assert_not_called()
            transaction,=app.state.commands.recent()['items']
            self.assertEqual(transaction['state'],'interrupted')
            self.assertEqual(app.state.driver._tags['CycleCommand']['RequestSequence'],0)

    def test_ambiguous_write_is_not_replayed_by_retry_or_runtime_restart(self):
        app=self.app()
        with TestClient(app) as client:
            self.configure(client)
            def failed_write(command,sequence):
                app.state.driver._tags['CycleCommand']['RequestSequence']=sequence
                raise ConnectionError('Synthetic loss after request mutation')
            with patch.object(app.state.driver,'write_command_request',side_effect=failed_write) as send:
                first=self.invoke(client)
                self.assertEqual(first.status_code,409,first.text)
                second=self.invoke(client)
                self.assertEqual(second.status_code,409,second.text)
                send.assert_called_once_with('cycle',1)
            record,=app.state.commands.recent()['items']
            self.assertEqual(record['state'],'uncertain')
        restarted=self.app()
        with TestClient(restarted) as client,patch.object(restarted.state.driver,'write_command_request') as send:
            result=self.invoke(client)
            self.assertEqual(result.status_code,409,result.text)
            send.assert_not_called()
            records=restarted.state.commands.recent()['items']
            self.assertEqual(len(records),1)
            self.assertEqual((records[0]['id'],records[0]['state']),(record['id'],'uncertain'))

    def test_worker_crash_never_submits_a_command(self):
        app=self.app()
        with TestClient(app) as client:
            self.configure(client,'crash')
            with patch.object(app.state.driver,'write_command_request') as send:
                result=self.invoke(client,'crash')
            self.assertEqual(result.status_code,503,result.text)
            send.assert_not_called()
            self.assertEqual(app.state.commands.recent()['items'],[])

    def test_recovery_rejects_changed_command_declarations(self):
        marker=self.root/'changed-commands'
        source=self.path.read_text(encoding='utf-8').replace(
            "request,commands=['cycle'])",f"request,commands=['cycle'] if not Path({str(marker)!r}).exists() else ['other'])")
        self.path.write_text(source,encoding='utf-8')
        app=self.app()
        with TestClient(app) as client:
            self.configure(client,'crash')
            app.state.application.script_actions.host.backoff=0.001
            self.assertEqual(self.invoke(client,'crash').status_code,503)
            marker.touch()
            time.sleep(0.01)
            state=client.get('/api/python-worker').json()
            result=client.post('/api/python-worker/restart',json=dict(project_instance=state['project_instance'],
                expected_revision=state['active_revision'],expected_attempts=state['attempts']))
            self.assertEqual(result.status_code,503,result.text)
            self.assertIn('catalog changed',app.state.application.script_actions.status()['recovery_error'])
            self.assertEqual(app.state.commands.recent()['items'],[])


class WorkerCommandProtocolTests(unittest.TestCase):
    def test_command_result_and_declaration_contracts_are_strict(self):
        message=CommandResult(version=1,kind='command_result',request_id='a'*32,command='Cycle_1',value={'ok':False})
        self.assertEqual(decode(encode(message)),message)
        self.assertNotEqual(CommandProposal(command='cycle'),{'command':'cycle'})
        for invalid in (['cycle']*2,['x'+str(n) for n in range(17)],['../x'],[1],['x'*61]):
            with self.subTest(invalid=invalid),self.assertRaises(ValidationError):
                ActionDefinition(name='propose',label='Propose',commands=invalid)
