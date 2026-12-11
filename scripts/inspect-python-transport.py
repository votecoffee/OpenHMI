"""Synthetic control-flow inspection of installed CPython Proactor cleanup.

Developer diagnostic only: calls a private installed method with a fake socket;
never patches Python and is not a native network/leak measurement.
"""
import argparse
import asyncio.proactor_events
import hashlib
import json
import marshal
from pathlib import Path
import sys
from types import SimpleNamespace


def cleanup_case(reset):
    calls = []
    class Socket:
        def fileno(self):
            return 42
        def shutdown(self, mode):
            calls.append('shutdown')
            if reset:
                raise ConnectionResetError(10054, 'Injected peer-reset shutdown failure')
        def close(self):
            calls.append('close')
    owner = SimpleNamespace(_called_connection_lost=False, _sock=Socket(),
        _protocol=SimpleNamespace(connection_lost=lambda exc: calls.append('protocol_lost')),
        _server=SimpleNamespace(_detach=lambda transport: calls.append('detach')))
    error = None
    method = asyncio.proactor_events._ProactorBasePipeTransport._call_connection_lost
    try:
        method(owner, None)
    except Exception as failure:
        error = repr(failure)
    return {'synthetic_shutdown_reset': reset, 'calls': calls, 'error': error,
            'socket_cleared': owner._sock is None, 'server_detached': owner._server is None,
            'marked_lost': owner._called_connection_lost}


def inspect_transport():
    method = asyncio.proactor_events._ProactorBasePipeTransport._call_connection_lost
    cases = [cleanup_case(False), cleanup_case(True)]
    return {'python': sys.version, 'executable': sys.executable,
            'module': asyncio.proactor_events.__file__,
            'method_code_sha256': hashlib.sha256(marshal.dumps(method.__code__)).hexdigest(),
            'cases': cases,
            'ok': all(item['error'] is None and item['socket_cleared'] and item['server_detached'] and item['marked_lost'] for item in cases),
            'limit': 'Synthetic installed-private-method control flow, not native network reproduction or leak counts.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='New retained JSON report')
    parser.add_argument('--require-cleanup', action='store_true', help='Fail if normal or injected-reset cleanup is incomplete')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output already exists; preserve it and choose a new report path')
    report = inspect_transport()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if args.require_cleanup and not report['ok'] else 0)


if __name__ == '__main__':
    main()
