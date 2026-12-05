"""Bounded frozen watchdog drills with a local-only pending command."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.error

from runtime_drill_http import request, wait_until
from windows_console_drill import api, check, console_processes, runtime_handle, run_controller


def worker(path):
    config = json.loads(path.read_text(encoding='utf-8')); work = path.parent
    kernel = api(); handles = []
    report = {'plc_connections': 0, 'soak': False, 'isolated_hidden_console': True, 'scenario': config['scenario']}
    try:
        wait_until(lambda: (work / 'job-assigned').exists(), 15, 'Owned job assignment')
        check(kernel.SetConsoleCtrlHandler(None, False))
        with (work / 'managed-runtime.log').open('wb') as log:
            manager = subprocess.Popen([config['manager'], 'package', '--root', config['applications'], 'launch',
                '--project', config['project'], '--port', str(config['port']), '--handlers', config['handler'],
                '--shutdown-timeout', '5', '--watchdog-restarts', '1'], cwd=work, stdout=log, stderr=log)
            check(kernel.SetConsoleCtrlHandler(None, True))
            def ready():
                if manager.poll() is not None: raise RuntimeError('Managed session exited before readiness')
                try:
                    state = request(config['port'], '/api/project')
                    return state if Path(config['marker']).exists() else None
                except OSError: return None
            initial = wait_until(ready, 60, 'Initial frozen runtime')
            assert initial['active']['connections'] == []
            assert 'watchdog_probe' in {item['name'] for item in request(config['port'], '/api/catalog')['actions']}
            wait_until(lambda: request(config['port'], '/api/tags')['samples'].get('WatchdogCommand', {}).get('quality') == 'good',
                       10, 'Local protocol freshness')
            ticket = request(config['port'], '/api/controls/watchdog_cycle/activate', {}, 'POST')['transaction']
            assert ticket['state'] == 'requested' and ticket['sequence'] == 1
            original_pid = int(Path(config['marker']).read_text())
            original = runtime_handle(kernel, original_pid, Path(config['runtime']), terminate=True); handles.append(original)
            assert console_processes(kernel) == {os.getpid(), manager.pid, original_pid}
            changed = subprocess.run([config['manager'], 'package', '--root', config['applications'], 'activate', config['other']],
                capture_output=True, text=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
            assert changed.returncode == 0 and json.loads(changed.stdout)['release'] == config['other']
            assert len(Path(config['writes']).read_text().splitlines()) == 1
            if config['scenario'] == 'integrity':
                payload = Path(config['payload'])
                assert payload.resolve().is_relative_to(Path(config['applications']).resolve())
                assert payload.is_file() and not payload.is_symlink() and payload.stat().st_nlink == 1
                original_bytes = payload.read_bytes()
                assert hashlib.sha256(original_bytes).hexdigest() == config['payload_sha256']
                (work / 'payload-original.txt').write_bytes(original_bytes)
                payload.write_bytes(original_bytes + b'\nOffline integrity refusal fixture.\n')
                altered = payload.read_bytes(); (work / 'payload-altered.txt').write_bytes(altered)
                report.update(payload_expected_sha256=config['payload_sha256'],
                              payload_observed_sha256=hashlib.sha256(altered).hexdigest())
            started = time.monotonic(); check(kernel.TerminateProcess(original, 73))
            assert kernel.WaitForSingleObject(original, 5000) == 0
            if config['scenario'] == 'integrity':
                code = manager.wait(timeout=15)
                text = (work / 'managed-runtime.log').read_text(encoding='utf-8')
                assert code == 1 and text.count('Recovery 1/1') == 1 and 'Recovery 2/' not in text
                assert 'Installed file hash mismatch: READ-ME.md' in text
                assert text.count('Started server process') == 1
                assert console_processes(kernel) == {os.getpid()}
                assert len(Path(config['marker']).read_text().splitlines()) == 1
                assert len(Path(config['writes']).read_text().splitlines()) == 1
                report.update(manager_exit_after_integrity_refusal=code, retry_count=1,
                              recovery_launch_refused=True, successful_recoveries=0,
                              runtime_pids={'original': original_pid})
                return
            def recovered():
                if manager.poll() is not None: raise RuntimeError('Watchdog exited before recovery')
                try:
                    state = request(config['port'], '/api/project')
                    return state if state['project_instance'] != initial['project_instance'] else None
                except OSError: return None
            current = wait_until(recovered, 45, 'Watchdog recovery')
            report['recovery_seconds'] = time.monotonic() - started
            assert report['recovery_seconds'] >= 2, 'Watchdog did not apply the expected backoff'
            assert current['project_id'] == initial['project_id']
            clients = console_processes(kernel); candidates = clients - {os.getpid(), manager.pid}
            assert len(candidates) == 1
            recovered_pid = candidates.pop(); assert recovered_pid != original_pid
            recovered_handle = runtime_handle(kernel, recovered_pid, Path(config['runtime']),
                                              terminate=config['scenario'] == 'budget'); handles.append(recovered_handle)
            assert request(config['port'], '/api/tags')['plc_hold'] is True
            assert 'watchdog_probe' not in {item['name'] for item in request(config['port'], '/api/catalog')['actions']}
            assert len(Path(config['marker']).read_text().splitlines()) == 1
            record = request(config['port'], f'/api/commands/{ticket["id"]}')
            assert record['state'] == 'uncertain' and record['sequence'] == 1
            report.update(recovery_instance_changed=True, pinned_runtime_image_verified=True,
                          startup_handler_omitted=True, recovery_hold=True, pending_transaction=record)
            # Opening another project in the recovery session must retain hold.
            created = request(config['port'], '/api/workspace/create', {'name': 'Other', 'title': 'Other offline project'}, 'POST')
            request(config['port'], '/api/workspace/open', {'file': created['file']}, 'POST')
            assert request(config['port'], '/api/tags')['plc_hold'] is True
            request(config['port'], '/api/workspace/open', {'file': Path(config['project']).name}, 'POST')
            assert request(config['port'], '/api/tags')['plc_hold'] is True
            report['hold_survives_project_switch'] = True
            # Deliberately release only the PLC-free fixture to detect a replay
            # that acquisition hold might otherwise conceal.
            state = request(config['port'], '/api/project')
            assert state['active']['connections'] == [] and state['draft']['connections'] == []
            state['draft']['title'] = 'Watchdog recovered local fixture'
            saved = request(config['port'], '/api/project/draft', {'project': state['draft'], 'expected_revision': state['draft_revision']}, 'PUT')
            request(config['port'], '/api/project/apply', {'expected_revision': saved['draft_revision']}, 'POST')
            def fresh_protocol():
                tags = request(config['port'], '/api/tags')
                return tags if tags['samples'].get('WatchdogCommand', {}).get('quality') == 'good' else None
            tags = wait_until(fresh_protocol, 10, 'Released local protocol')
            assert tags['plc_hold'] is False and tags['values']['WatchdogCommand']['RequestSequence'] == 0
            try:
                request(config['port'], '/api/controls/watchdog_cycle/activate', {}, 'POST')
                raise AssertionError('Uncertain command admitted a repeated request')
            except urllib.error.HTTPError as error: assert error.code == 409
            records = request(config['port'], '/api/commands?command_id=watchdog_cycle')['items']
            assert len(records) == 1 and records[0]['id'] == ticket['id'] and records[0]['state'] == 'uncertain'
            assert sum(event['state'] == 'requested' for event in records[0]['events']) == 1
            assert len(Path(config['writes']).read_text().splitlines()) == 1
            assert len(Path(config['marker']).read_text().splitlines()) == 1
            assert console_processes(kernel) == {os.getpid(), manager.pid, recovered_pid}
            report.update(local_request_sequence_after_release=0, command_not_reissued=True,
                          repeated_operator_request_rejected=True, transaction_count=1)
            if config['scenario'] == 'budget':
                check(kernel.TerminateProcess(recovered_handle, 74))
            else:
                check(kernel.GenerateConsoleCtrlEvent(0, 0))
            code = manager.wait(timeout=15)
            assert code == (74 if config['scenario'] == 'budget' else 0)
            assert kernel.WaitForSingleObject(recovered_handle, 5000) == 0
            report['manager_exit_after_recovery_stop'] = code
            report['retry_budget_exhausted'] = config['scenario'] == 'budget'
            report['console_clients_verified'] = sorted({os.getpid(), manager.pid, recovered_pid})
            report['runtime_pids'] = {'original': original_pid, 'recovered': recovered_pid}
        text = (work / 'managed-runtime.log').read_text(encoding='utf-8')
        assert text.count('Recovery 1/1') == 1 and 'Recovery 2/' not in text
        assert 'startup handlers omitted' in text
        assert text.count('Started server process') == 2
        if config['scenario'] == 'success': assert 'Application shutdown complete' in text
        report['retry_count'] = 1
    except BaseException as error:
        report['error'] = f'{type(error).__name__}: {error}'; raise
    finally:
        for handle in handles: kernel.CloseHandle(handle)
        (work / 'worker-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--manager', type=Path)
    parser.add_argument('--applications', type=Path)
    parser.add_argument('--release')
    parser.add_argument('--other')
    parser.add_argument('--work', type=Path)
    parser.add_argument('--scenario', choices=('success', 'budget', 'integrity'), default='success')
    args = parser.parse_args()
    if sys.platform != 'win32': parser.error('Windows is required')
    if args.worker: worker(args.worker.resolve()); return
    if not all((args.manager, args.applications, args.release, args.other, args.work)):
        parser.error('Supply manager, applications, release, other and new work paths')
    from openhmi.package_manager import Packages
    from openhmi.projects import ProjectStore, default_project
    from openhmi.project_models import Project
    manager, applications, work = args.manager.resolve(), args.applications.resolve(), args.work.resolve()
    if work.is_relative_to(applications) or applications.is_relative_to(work): parser.error('Use separate work and applications roots')
    packages = Packages(applications); packages.verify(args.release); packages.verify(args.other); packages.activate(args.release)
    work.mkdir(parents=True, exist_ok=False)
    project = default_project().model_dump()
    project['tags'].append({'name': 'WatchdogCommand', 'type': 'struct', 'writable': True,
        'members': {'RequestSequence': 'integer', 'AcceptedSequence': 'integer', 'CompletedSequence': 'integer', 'ResultCode': 'integer', 'Permit': 'boolean'},
        'initial': {'RequestSequence': 0, 'AcceptedSequence': 0, 'CompletedSequence': 0, 'ResultCode': 0, 'Permit': True}})
    project['commands'] = [{'id': 'watchdog_cycle', 'name': 'Local watchdog fixture', 'root_tag': 'WatchdogCommand',
                            'permit_member': 'Permit', 'timeout_seconds': 120}]
    project['controls'].append({'id': 'watchdog_cycle', 'kind': 'button', 'label': 'Local command', 'mode': 'command', 'command': 'watchdog_cycle'})
    library = work / 'projects'; library.mkdir(); database = library / 'Watchdog.openhmi.sqlite3'
    store = ProjectStore(database, initial_project=Project.model_validate(project))
    try: assert store.snapshot()['active']['connections'] == []
    finally: store.close()
    case = work / 'case'; case.mkdir(); marker, writes = case / 'startup-pid', case / 'local-writes.jsonl'
    handler = case / 'fixture-handler.py'
    handler.write_text('import json, os\nfrom pathlib import Path\n'
        'def register(application):\n'
        f'    with Path({str(marker)!r}).open("a") as log: log.write(str(os.getpid()) + "\\n")\n'
        '    application.register_action("watchdog_probe", "Offline probe", lambda app: None)\n'
        '    original = application.driver.write_command_request\n'
        '    def observed(command, sequence):\n'
        f'        with Path({str(writes)!r}).open("a") as log: log.write(json.dumps([command, sequence]) + "\\n")\n'
        '        return original(command, sequence)\n'
        '    application.driver.write_command_request = observed\n', encoding='utf-8')
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0)); port = reservation.getsockname()[1]
    config = {'manager': str(manager), 'applications': str(applications), 'runtime': str(packages.release(args.release) / 'OpenHMI/OpenHMI.exe'),
              'project': str(database), 'port': port, 'handler': str(handler), 'marker': str(marker), 'writes': str(writes),
              'other': args.other, 'scenario': args.scenario}
    payload = packages.release(args.release) / 'OpenHMI/READ-ME.md'
    config.update(payload=str(payload), payload_sha256=hashlib.sha256(payload.read_bytes()).hexdigest())
    report = run_controller(Path(__file__), case, config, timeout=120)
    store = ProjectStore(database)
    try:
        assert store._db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        if args.scenario == 'integrity':
            rows = store._db.execute('SELECT state, sequence FROM command_transaction').fetchall()
            assert [tuple(row) for row in rows] == [('requested', 1)], rows
            assert store._db.execute("SELECT COUNT(*) FROM command_event WHERE state = 'requested'").fetchone()[0] == 1
            report['pending_transaction_unchanged'] = True
    finally: store.close()
    if args.scenario == 'integrity':
        assert packages.current()['release'] == args.other
        packages.verify(args.other)
        report['altered_installed_copy_preserved'] = True
    else: packages.activate(args.release)
    report.update(release=args.release, other_release=args.other, project_integrity=True)
    (work / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
