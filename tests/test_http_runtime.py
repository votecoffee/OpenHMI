"""Supported runner ownership; no policy changes or swallowed callback errors."""
import asyncio
from contextlib import nullcontext, redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from openhmi.http_runtime import run_http_server
from openhmi import launcher


class HTTPRuntimeTests(unittest.TestCase):
    def test_auto_delegates_to_uvicorn_without_creating_another_loop(self):
        server = SimpleNamespace(run=Mock(return_value='completed'))
        sockets = [object()]
        self.assertEqual(run_http_server(server, sockets=sockets), 'completed')
        server.run.assert_called_once_with(sockets=sockets)

    def test_selector_runs_serve_on_its_owned_loop_and_closes_it(self):
        observed = []
        sockets = [object()]
        async def serve(*, sockets):
            observed.append((asyncio.get_running_loop(), sockets))
            return 'completed'
        self.assertEqual(run_http_server(SimpleNamespace(serve=serve), sockets=sockets, http_loop='selector'), 'completed')
        self.assertIsInstance(observed[0][0], asyncio.SelectorEventLoop)
        self.assertIs(observed[0][1], sockets)
        self.assertTrue(observed[0][0].is_closed())
        with self.assertRaises(RuntimeError):
            asyncio.get_event_loop()

    def test_selector_propagates_server_failure_and_unknown_mode_does_not_start(self):
        observed = []
        async def serve(**kwargs):
            observed.append(asyncio.get_running_loop())
            raise RuntimeError('Server failure')
        with self.assertRaisesRegex(RuntimeError, 'Server failure'):
            run_http_server(SimpleNamespace(serve=serve), sockets=[], http_loop='selector')
        self.assertTrue(observed[0].is_closed())
        server = SimpleNamespace(run=Mock())
        with self.assertRaisesRegex(ValueError, 'Unknown HTTP event loop'):
            run_http_server(server, sockets=[], http_loop='invalid')
        server.run.assert_not_called()

    def test_launcher_forwards_explicit_selector_and_rejects_unknown_mode_before_storage(self):
        observed = []
        async def serve(*, sockets):
            observed.append((type(asyncio.get_running_loop()), sockets))
        with TemporaryDirectory() as directory:
            project = Path(directory) / 'Runtime' / 'Project.sqlite3'
            with patch.object(launcher, 'bind_loopback', return_value=nullcontext(None)), \
                 patch.object(launcher, 'self_check'), patch('logging.config.dictConfig'), \
                 patch('openhmi.workspace.ProjectWorkspace', return_value=object()), \
                 patch('uvicorn.Server', return_value=SimpleNamespace(started=True, serve=serve)):
                launcher.main(['--project', str(project), '--http-loop', 'selector'])
            self.assertEqual(observed, [(asyncio.SelectorEventLoop, [None])])
            absent = Path(directory) / 'Absent' / 'Project.sqlite3'
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                launcher.main(['--project', str(absent), '--http-loop', 'unknown'])
            self.assertEqual(error.exception.code, 2)
            self.assertFalse(absent.parent.exists())
