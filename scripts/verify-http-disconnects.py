"""Finite loopback-only HTTP disconnect probe; never connects to a PLC."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import socket
import struct
import sys
import threading
import time
from urllib.request import ProxyHandler, build_opener

import uvicorn
from uvicorn.protocols.http.h11_impl import H11Protocol

from openhmi.http_runtime import run_http_server
from openhmi.server import create_app


def probe(work, mode):
    work.mkdir(parents=True, exist_ok=False)
    app = create_app(work / 'Disconnect.openhmi.sqlite3')
    def forbid_plc(*args, **kwargs):
        raise AssertionError('Offline disconnect probe forbids PLC transport')
    app.state.driver.factory = forbid_plc
    transports, callbacks, failures, loops = [], [], [], []
    accepted = threading.Condition()

    class TrackedHTTP(H11Protocol):
        def connection_made(self, transport):
            super().connection_made(transport)
            with accepted:
                transports.append(transport)
                accepted.notify_all()

    original_lifespan = app.router.lifespan_context
    @asynccontextmanager
    async def observed_lifespan(application):
        loop = asyncio.get_running_loop()
        loops.append(loop)
        previous = loop.get_exception_handler()
        def observe(current_loop, context):
            error = context.get('exception')
            callbacks.append({'message': context.get('message'), 'exception': repr(error)})
            # Evidence capture must not suppress ordinary runtime diagnostics.
            if previous:
                previous(current_loop, context)
            else:
                current_loop.default_exception_handler(context)
        loop.set_exception_handler(observe)
        # This probe owns the loop. Keep observing through Runner shutdown too.
        async with original_lifespan(application):
            yield
    app.router.lifespan_context = observed_lifespan
    report = {'mode': mode, 'python': sys.version.split()[0], 'cases': [], 'callback_errors': callbacks}
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0)); listener.listen()
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', access_log=False, lifespan='on',
                                              http=TrackedHTTP, ws='none', loop='asyncio', timeout_graceful_shutdown=3))
        def serve():
            try:
                run_http_server(server, sockets=[listener], http_loop=mode)
            except BaseException as error:
                failures.append(repr(error))
        thread = threading.Thread(target=serve, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(.02)
            if not server.started:
                raise RuntimeError(f'Probe startup failed: {failures}')
            opener = build_opener(ProxyHandler({}))
            def snapshot():
                with opener.open(f'http://127.0.0.1:{port}/api/project', timeout=3) as response:
                    return json.load(response)
            initial = snapshot()
            if initial['active'].get('connections'):
                raise AssertionError('Probe fixture unexpectedly contains PLC connections')
            # Six reset cases and two graceful closes, never an endurance test.
            for index in range(2):
                for kind in ('idle', 'partial-header', 'response-started', 'graceful'):
                    with accepted:
                        count = len(transports)
                    with socket.create_connection(('127.0.0.1', port), timeout=3) as client:
                        with accepted:
                            if not accepted.wait_for(lambda: len(transports) > count, timeout=3):
                                raise RuntimeError('Server did not accept probe connection')
                        if kind == 'partial-header':
                            client.sendall(b'GET /api/project HTTP/1.1\r\nHost: localhost\r\n')
                        elif kind in ('response-started', 'graceful'):
                            client.sendall(b'GET /api/project HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n')
                            if client.recv(1) != b'H':
                                raise RuntimeError('Expected HTTP response start')
                            if kind == 'graceful':
                                while client.recv(65536):
                                    pass
                        if kind != 'graceful':
                            linger = struct.pack('hh' if sys.platform == 'win32' else 'ii', 1, 0)
                            client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)
                    after = snapshot()
                    if (after['draft_revision'], after['active_revision']) != (initial['draft_revision'], initial['active_revision']):
                        raise AssertionError('Read-only disconnect probe changed project revisions')
                    report['cases'].append({'cycle': index + 1, 'kind': kind, 'followup_http': True})
        except Exception as error:
            report['error'] = repr(error)
        finally:
            server.should_exit = True
            thread.join(10)
            report['server_exited'] = not thread.is_alive()
            report['server_failures'] = failures
            report['remaining_protocols'] = len(server.server_state.connections)
            report['loop'] = type(loops[0]).__name__ if loops else None
            report['loop_closed'] = bool(loops and loops[0].is_closed())
            report['accepted_transports'] = len(transports)
            report['open_transport_sockets'] = sum(1 for transport in transports
                if (sock := transport.get_extra_info('socket')) is not None and sock.fileno() != -1)
            if not thread.is_alive():
                app.state.driver.close(); app.state.store.close()
    report['ok'] = (not report.get('error') and len(report['cases']) == 8 and not callbacks and not failures
                    and report['server_exited'] and report['loop_closed']
                    and report['remaining_protocols'] == 0 and report['open_transport_sockets'] == 0)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True, help='New owned scratch directory')
    parser.add_argument('--http-loop', choices=('auto', 'selector'), default='auto')
    parser.add_argument('--output', type=Path, required=True, help='New retained JSON report')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output already exists; preserve it and choose a new report path')
    report = probe(args.work, args.http_loop)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report['ok'] else 1)


if __name__ == '__main__':
    main()
