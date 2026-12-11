"""Bounded real spawn-process faults on local JSON-only fixtures; no PLC access."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import time
import struct
import hashlib
import os
import py_compile
import unittest
from unittest.mock import patch

from openhmi import script_host
from openhmi.script_host import ScriptHost, WorkerBusy, WorkerCallFailed, WorkerUnavailable
from openhmi.script_protocol import CommandResult, Ready, Result
from openhmi.script_transport import receive_message, send_message
from tests.test_script_protocol import CONTEXT

HANDLERS = '''
import os
import sys
from pathlib import Path
from threading import Event

def echo(value, context):
    return {'value': value, 'context': context, 'pid': os.getpid(),
            'services_loaded': [name for name in ('openhmi.server', 'openhmi.logix', 'openhmi.security')
                                if name in sys.modules]}

def fail(value, context):
    raise ValueError('private failure text')

def invalid(value, context):
    return float('nan')

def large(value, context):
    return 'x' * (256 * 1024)

def hang(value, context):
    Path(value).write_text('entered', encoding='utf-8')
    Event().wait()

def exit_now(value, context):
    with Path(value).open('a', encoding='utf-8') as stream:
        stream.write('once\\n')
    os._exit(17)

def register_worker(registry):
    for name in ('echo', 'fail', 'invalid', 'large', 'hang', 'exit_now'):
        registry.register_action(name, name, globals()[name])
'''


def wrong_reply_worker(connection, path):
    connection.setblocking(False)
    try:
        send_message(connection, Ready(version=1, kind='ready', actions=[dict(name='echo', label='Echo')]),
                     deadline=time.monotonic() + 2)
        request = receive_message(connection, deadline=time.monotonic() + 2)
        send_message(connection, Result(version=1, kind='result', request_id='0' * 32, value=request.payload),
                     deadline=time.monotonic() + 2)
    finally:
        connection.close()


def malformed_worker(connection, path):
    connection.setblocking(False)
    try:
        send_message(connection, Ready(version=1, kind='ready', actions=[dict(name='echo', label='Echo')]),
                     deadline=time.monotonic() + 2)
        receive_message(connection, deadline=time.monotonic() + 2)
        connection.setblocking(True)
        connection.sendall(struct.pack('!I', 3) + b'bad')
    finally:
        connection.close()


def undeclared_command_worker(connection, path):
    connection.setblocking(False)
    try:
        send_message(connection,Ready(version=1,kind='ready',actions=[dict(name='echo',label='Echo')]),
                     deadline=time.monotonic()+2)
        request=receive_message(connection,deadline=time.monotonic()+2)
        send_message(connection,CommandResult(version=1,kind='command_result',request_id=request.request_id,
                                             command='cycle',value=None),deadline=time.monotonic()+2)
    finally:
        connection.close()


class ScriptHostTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / 'handlers.py'
        self.path.write_text(HANDLERS, encoding='utf-8')

    def host(self, **options):
        host = ScriptHost(self.path, **options)
        self.addCleanup(host.close)
        return host

    def wait_for(self, predicate):
        deadline = time.monotonic() + 5
        while not predicate():
            if time.monotonic() >= deadline:
                self.fail('Fixture did not reach its controlled boundary')
            time.sleep(0.01)

    def test_real_child_round_trip_status_copy_and_idle_shutdown(self):
        import os
        host = self.host()
        host.start()
        value = host.invoke('echo', {'text': '工位 001', 'off': False}, CONTEXT)
        self.assertNotEqual(value['pid'], os.getpid())
        self.assertEqual(value['services_loaded'], [])
        self.assertEqual(value['context'], CONTEXT)
        self.assertEqual(value['value'], {'text': '工位 001', 'off': False})
        status = host.status()
        status['actions'][0]['name'] = 'changed'
        self.assertEqual(host.status()['actions'][0]['name'], 'echo')
        status['actions'][0]['read_tags'].append('Changed')
        self.assertEqual(host.status()['actions'][0]['read_tags'], [])
        status['actions'][0]['commands'].append('cycle')
        self.assertEqual(host.status()['actions'][0]['commands'], [])
        host.close()
        self.assertEqual(host.status()['phase'], 'closed')
        self.assertIsNone(host._process)
        with self.assertRaises(WorkerUnavailable):
            host.start()

    def test_handler_and_invalid_result_failures_keep_worker_usable(self):
        host = self.host()
        host.start()
        for action, code in [('fail', 'handler_error'), ('invalid', 'invalid_result'), ('large', 'invalid_result')]:
            with self.subTest(action=action), self.assertRaises(WorkerCallFailed) as caught:
                host.invoke(action, None, CONTEXT)
            self.assertEqual(caught.exception.code, code)
            self.assertTrue(caught.exception.uncertain)
            self.assertNotIn('private', str(caught.exception))
            self.assertEqual(host.status()['phase'], 'ready')
        self.assertEqual(host.invoke('echo', 7, CONTEXT)['value'], 7)

    def test_rejected_input_or_unknown_action_does_not_consume_worker(self):
        host = self.host()
        host.start()
        with self.assertRaises(ValueError):
            host.invoke('echo', 'x' * (256 * 1024), CONTEXT)
        with self.assertRaises(KeyError):
            host.invoke('missing', None, CONTEXT)
        cancel = Event()
        cancel.set()
        with self.assertRaises(WorkerCallFailed) as caught:
            host.invoke('echo', None, CONTEXT, cancel=cancel)
        self.assertFalse(caught.exception.uncertain)
        self.assertEqual(host.status()['phase'], 'ready')

    def test_deadline_terminates_hung_handler_and_never_replays(self):
        host = self.host(call_timeout=0.5, backoff=0.05, restart_limit=1)
        host.start()
        marker = self.root / 'entered.txt'
        with self.assertRaises(WorkerCallFailed) as caught:
            host.invoke('hang', str(marker), CONTEXT)
        self.assertTrue(marker.exists())
        self.assertEqual(caught.exception.code, 'deadline')
        self.assertTrue(caught.exception.uncertain)
        self.assertEqual(host.status()['phase'], 'fault')
        self.assertIsNone(host._process)
        self.wait_for(lambda: time.monotonic() >= host.status()['retry_at'])
        host.start()
        self.assertEqual(host.invoke('echo', 3, CONTEXT)['value'], 3)
        self.assertEqual(host.status()['attempts'], 2)

    def test_cancel_and_overload_with_no_queued_invocation(self):
        host = self.host(call_timeout=10)
        host.start()
        cancel = Event()
        marker = self.root / 'entered.txt'
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(host.invoke, 'hang', str(marker), CONTEXT, cancel=cancel)
            self.wait_for(marker.exists)
            self.assertEqual(host.status()['phase'], 'busy')
            with self.assertRaises(WorkerBusy):
                host.invoke('echo', None, CONTEXT)
            cancel.set()
            with self.assertRaises(WorkerCallFailed) as caught:
                future.result(timeout=3)
            self.assertEqual(caught.exception.code, 'cancelled')
        self.assertIsNone(host._process)

    def test_close_cancels_active_call_and_reaps_only_owned_worker(self):
        first, second = self.host(call_timeout=10), self.host()
        first.start()
        second.start()
        marker = self.root / 'entered.txt'
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(first.invoke, 'hang', str(marker), CONTEXT)
            self.wait_for(marker.exists)
            first.close()
            with self.assertRaises(WorkerCallFailed):
                future.result(timeout=3)
        self.assertEqual(first.status()['phase'], 'closed')
        self.assertIsNone(first._process)
        self.assertEqual(second.invoke('echo', True, CONTEXT)['value'], True)

    def test_process_exit_preserves_unknown_outcome_and_restart_budget(self):
        host = self.host(backoff=0.1, restart_limit=0)
        host.start()
        marker = self.root / 'calls.txt'
        with self.assertRaises(WorkerCallFailed) as caught:
            host.invoke('exit_now', str(marker), CONTEXT)
        self.assertTrue(caught.exception.uncertain)
        self.assertEqual(marker.read_text(), 'once\n')
        with self.assertRaises(WorkerUnavailable):
            host.start()
        self.assertEqual(marker.read_text(), 'once\n')
        self.assertEqual(host.status()['attempts'], 1)

    def test_wrong_reply_id_faults_host_without_returning_value(self):
        for target in (wrong_reply_worker, malformed_worker, undeclared_command_worker):
            with self.subTest(target=target.__name__):
                host = self.host()
                with patch.object(script_host, 'worker_main', target):
                    host.start()
                with self.assertRaises(WorkerCallFailed) as caught:
                    host.invoke('echo', 'must not be accepted', CONTEXT)
                self.assertEqual(caught.exception.code, 'transport_failed')
                self.assertEqual(host.status()['phase'], 'fault')
                self.assertIsNone(host._process)

    def test_hung_startup_obeys_deadline_and_closes_owned_resources(self):
        marker = self.root / 'startup.txt'
        self.path.write_text('from pathlib import Path\nfrom threading import Event\n'
                             f'Path({str(marker)!r}).write_text("entered")\nEvent().wait()\n', encoding='utf-8')
        host = self.host(startup_timeout=1.5)
        with self.assertRaises(TimeoutError):
            host.start()
        self.assertTrue(marker.exists())
        self.assertEqual(host.status()['phase'], 'fault')
        self.assertIsNone(host._process)
        self.assertIsNone(host._connection)

    def test_spawn_failure_keeps_original_exception_and_closes_unstarted_process(self):
        host = self.host()
        context = script_host.multiprocessing.get_context('spawn')
        process = context.Process(target=wrong_reply_worker)
        failure = OSError('controlled spawn failure')
        with patch.object(script_host.multiprocessing, 'get_context') as get_context:
            get_context.return_value.Process.return_value = process
            with patch.object(process, 'start', side_effect=failure), self.assertRaises(OSError) as caught:
                host.start()
        self.assertIs(caught.exception, failure)
        self.assertIsNone(host._process)
        self.assertIsNone(host._connection)

    def test_close_during_startup_cancels_registration_and_prevents_replacement(self):
        marker = self.root / 'startup.txt'
        self.path.write_text('from pathlib import Path\nfrom threading import Event\n'
                             f'Path({str(marker)!r}).write_text("entered")\nEvent().wait()\n', encoding='utf-8')
        host = self.host(startup_timeout=10)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(host.start)
            self.wait_for(marker.exists)
            host.close()
            with self.assertRaises(RuntimeError):
                future.result(timeout=3)
        self.assertEqual(host.status()['phase'], 'closed')
        self.assertIsNone(host._process)
        with self.assertRaises(WorkerUnavailable):
            host.start()

    def test_registration_failure_is_contained_and_backoff_is_enforced(self):
        self.path.write_text('raise RuntimeError("private initialization error")\n', encoding='utf-8')
        host = self.host(backoff=2)
        with self.assertRaises(WorkerUnavailable):
            host.start()
        self.assertEqual(host.status()['phase'], 'fault')
        self.assertIsNone(host._process)
        with self.assertRaisesRegex(WorkerUnavailable, 'backoff'):
            host.start()
        self.assertEqual(host.status()['attempts'], 1)

    def test_dataclass_module_registration_is_available_during_import(self):
        self.path.write_text('from __future__ import annotations\nfrom dataclasses import dataclass\n'
                             '@dataclass\nclass Settings:\n    label: str = "computed"\n'
                             'def calculate(value, context):\n    return Settings().label\n'
                             'def register_worker(registry):\n'
                             '    registry.register_action("calculate", "Calculate", calculate)\n', encoding='utf-8')
        host = self.host()
        host.start()
        self.assertEqual(host.invoke('calculate', None, CONTEXT), 'computed')

    def test_invalid_configuration_is_rejected_without_spawning(self):
        for options in [dict(call_timeout=True), dict(call_timeout=float('inf')),
                        dict(startup_timeout=301), dict(backoff=31), dict(backoff=0),
                        dict(restart_limit=True), dict(restart_limit=11)]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                ScriptHost(self.path, **options)

    def test_parent_guard_rejection_keeps_worker_ready_without_dispatch(self):
        host = self.host()
        host.start()
        @contextmanager
        def denied(request_id):
            self.assertEqual(len(request_id), 32)
            raise ValueError('Parent rejected the dispatch')
            yield
        with self.assertRaisesRegex(ValueError, 'Parent rejected'):
            host.invoke('echo', None, CONTEXT, dispatch_guard=denied)
        self.assertEqual(host.status()['phase'], 'ready')
        self.assertEqual(host.invoke('echo', 1, CONTEXT)['value'], 1)

    def test_pinned_source_rejects_mismatch_before_module_execution(self):
        marker = self.root / 'must-not-run'
        self.path.write_text(f'from pathlib import Path\nPath({str(marker)!r}).touch()\n', encoding='utf-8')
        host = self.host()
        with self.assertRaises(WorkerUnavailable):
            host.start(source_sha256='0' * 64)
        self.assertFalse(marker.exists())
        self.assertIsNone(host._process)

    def test_pinned_source_ignores_stale_timestamp_bytecode(self):
        source = ('def calculate(payload, context):\n    return "old"\n'
                  'def register_worker(r):\n    r.register_action("calculate", "Calculate", calculate)\n')
        self.path.write_text(source, encoding='utf-8')
        before = self.path.stat()
        py_compile.compile(str(self.path), doraise=True)
        updated = source.replace('"old"', '"new"').encode()
        self.path.write_bytes(updated)
        os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns))
        host = self.host()
        host.start(source_sha256=hashlib.sha256(updated).hexdigest())
        self.assertEqual(host.invoke('calculate', None, CONTEXT), 'new')

    def test_worker_crash_does_not_stop_independent_hmi_service(self):
        from fastapi.testclient import TestClient
        from openhmi.server import create_app
        app = create_app()
        with patch.object(app.state.driver, 'factory', side_effect=AssertionError('No PLC access')):
            with TestClient(app) as client:
                host = self.host()
                host.start()
                with self.assertRaises(WorkerCallFailed):
                    host.invoke('exit_now', str(self.root / 'calls.txt'), CONTEXT)
                self.assertEqual(client.get('/api/project/active').status_code, 200)
                self.assertEqual(client.get('/api/tags').status_code, 200)
                self.assertEqual(client.post('/api/actions/toggle_motor', json={}).status_code, 200)


if __name__ == '__main__':
    unittest.main()
