"""Bounded frozen worker crash/recovery/shutdown proof in an owned hidden Windows job."""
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
import urllib.request
import http.cookiejar

from runtime_drill_http import wait_until
from windows_console_drill import api, check, run_controller, runtime_handle
from packaged_worker_extensions import CAPABILITIES, WORKER_SOURCE, add_project_fixture, check_retained_command, check_snapshot, exercise
from packaged_transport_fixture import append_transport_checks, verify_transport_report

PASSWORD = 'PackagedWorkerTestOnly-2026!'


def worker(config_path):
    config = json.loads(config_path.read_text(encoding='utf-8'))
    work = config_path.parent
    kernel = api()
    report = {'plc_connections': 0, 'soak': False, 'managed': config['managed'], 'executable_sha256': config['sha256']}
    handles = []
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(path, data=None, timeout=3):
        body = json.dumps(data).encode() if data is not None else None
        query = urllib.request.Request(f'http://127.0.0.1:{config["port"]}' + path, body,
                                      {'Content-Type': 'application/json'})
        try:
            response = opener.open(query, timeout=timeout)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, {key.lower(): value for key, value in response.headers.items()}, json.load(response)

    def ready(process):
        if process.poll() is not None:
            raise RuntimeError('Owned runtime exited before HTTP readiness')
        try:
            code, _, data = request('/api/project')
            return data if code == 200 else None
        except OSError:
            return None

    def login():
        assert request('/api/security/login', {'name': 'admin', 'password': PASSWORD})[0] == 200

    def events():
        return [json.loads(line) for line in Path(config['events']).read_text(encoding='utf-8').splitlines()]

    try:
        wait_until(lambda: (work / 'job-assigned').exists(), 15, 'Owned job assignment')
        temporary = work / 'runtime-temp'; temporary.mkdir()
        os.environ['TEMP'] = os.environ['TMP'] = str(temporary)
        check(kernel.SetConsoleCtrlHandler(None, False))
        command = [config['executable']]
        if config['managed']:
            command += ['package', '--root', config['applications'], 'launch', '--watchdog-restarts', '1', '--shutdown-timeout', '8']
        command += ['--project', config['project'], '--port', str(config['port']),
                    '--handlers', config['legacy'], '--worker-handlers', config['worker']]
        started = time.monotonic()
        with (work / 'runtime.log').open('wb') as log:
            process = subprocess.Popen(command, stdout=log, stderr=log)
            check(kernel.SetConsoleCtrlHandler(None, True))
            initial = wait_until(lambda: ready(process), 60, 'Frozen HMI readiness')
            report['http_ready_seconds'] = round(time.monotonic() - started, 3)
            assert initial['active']['connections'] == []
            login()
            state = request('/api/python-worker')[2]
            assert state['phase'] == 'ready' and state['attempts'] == 1, state
            assert state['source_sha256'] == config['worker_sha256']
            probe = request('/api/actions/fixture_probe', {'control_id': 'probe'})
            assert probe[0] == 200 and probe[2]['result']['user'] == 'admin', probe
            original_worker = probe[2]['result']['pid']
            if config.get('transport_check'):
                parent_transport = json.loads(Path(config['transport_parent']).read_text(encoding='utf-8'))
                worker_transport = probe[2]['result']['transport_cleanup']
                for checked in (parent_transport, worker_transport):
                    verify_transport_report(checked, config['expected_python'], config['transport_source'])
                report.update(transport_parent=parent_transport, transport_worker=worker_transport)
            handle = runtime_handle(kernel, original_worker, Path(config['runtime'])); handles.append(handle)
            transaction = exercise(request) if config['extensions'] else None
            expected_events = ['start', 'command', 'call', 'start'] if config['extensions'] else ['start', 'call', 'start']
            failure = request('/api/actions/fixture_crash', {'control_id': 'toggle'})
            assert failure[0] == 503 and failure[1]['x-openhmi-audit-status'] == 'uncertain', failure
            assert kernel.WaitForSingleObject(handle, 5000) == 0
            assert request('/api/project')[2]['project_instance'] == initial['project_instance']
            state = wait_until(lambda: (value if (value := request('/api/python-worker')[2])['can_restart'] else None),
                               5, 'Explicit recovery eligibility')
            recovered = request('/api/python-worker/restart', {
                'project_instance': state['project_instance'], 'expected_revision': state['active_revision'],
                'expected_attempts': state['attempts'], 'reason': 'Synthetic packaged recovery qualification'}, timeout=15)
            assert recovered[0] == 200 and recovered[2]['phase'] == 'ready' and recovered[2]['attempts'] == 2, recovered
            assert recovered[1]['x-openhmi-audit-status'] == 'succeeded'
            probe = request('/api/actions/fixture_probe', {'control_id': 'probe'})
            assert probe[0] == 200 and probe[2]['result']['pid'] != original_worker
            if config.get('transport_check'):
                recovered_transport = probe[2]['result']['transport_cleanup']
                verify_transport_report(recovered_transport, config['expected_python'], config['transport_source'])
                report['transport_worker_after_recovery'] = recovered_transport
            replacement = runtime_handle(kernel, probe[2]['result']['pid'], Path(config['runtime'])); handles.append(replacement)
            assert [event['event'] for event in events()] == expected_events
            if transaction is not None:
                check_snapshot(request)
                check_retained_command(request, transaction)
                report.update(typed_cached_snapshots=True, unknown_tag_quality=True,
                              plain_json_inert=True, parent_command_submitted=True,
                              command_transaction=transaction['id'], command_sequence=transaction['sequence'],
                              command_survived_worker_recovery=True)
            rows = request('/api/activity')[2]['items']
            assert any(row['operation'] == 'python_worker_restart' and row['status'] == 'succeeded' for row in rows)
            assert any(row['operation'] == 'python_action' and row['status'] == 'uncertain' for row in rows)
            report.update(default_worker_startup_deadline_seconds=5, default_deadline_passed=True,
                          worker_crash_contained=True, explicit_recovery=True, prior_action_not_replayed=True,
                          worker_identity=probe[2]['result']['user'])
            if config['managed']:
                runtime_pid = int(Path(config['runtime_pid']).read_text())
                runtime = runtime_handle(kernel, runtime_pid, Path(config['runtime']), terminate=True); handles.append(runtime)
                check(kernel.TerminateProcess(runtime, 74))
                assert kernel.WaitForSingleObject(runtime, 5000) == 0
                # The worker must observe parent-socket loss, not remain orphaned.
                assert kernel.WaitForSingleObject(replacement, 10000) == 0
                def held_recovery():
                    current = ready(process)
                    return current if current and current['project_instance'] != initial['project_instance'] else None
                current = wait_until(held_recovery, 60, 'Held watchdog recovery')
                assert request('/api/tags')[2]['plc_hold'] is True
                login()
                assert request('/api/python-worker')[0] == 404
                assert 'fixture_crash' not in {item['name'] for item in request('/api/catalog')[2]['actions']}
                assert int(Path(config['runtime_pid']).read_text()) == runtime_pid
                assert [event['event'] for event in events()] == expected_events
                if transaction is not None:
                    check_retained_command(request, transaction, restarted=True)
                    assert 'fixture_command' not in {item['name'] for item in request('/api/catalog')[2]['actions']}
                    report.update(command_retained_uncertain_after_restart=True, command_not_replayed=True)
                report.update(watchdog_recovery_held=True, startup_modules_omitted=True,
                              worker_exited_after_parent_loss=True)
            check(kernel.GenerateConsoleCtrlEvent(0, 0))
            code = process.wait(timeout=30)
            assert code == 0, code
            report['console_exit'] = code
    except BaseException as error:
        report['error'] = f'{type(error).__name__}: {error}'
        raise
    finally:
        for handle in handles:
            kernel.CloseHandle(handle)
        (work / 'worker-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--archive', type=Path, required=True, help='Matching clean-source ZIP, also used for managed installation')
    parser.add_argument('--work', type=Path, required=True, help='New owned retained folder, never a live library')
    parser.add_argument('--managed', action='store_true')
    parser.add_argument('--extensions', action='store_true', help='Also qualify declared snapshots and parent command proposals')
    parser.add_argument('--transport-check', action='store_true', help='Require actual frozen parent/worker reset-cleanup diagnostics')
    args = parser.parse_args()
    executable, archive, work = args.executable.resolve(), args.archive.resolve(), args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    bundle = executable.parent if (executable.parent / 'manifest.json').exists() else executable.parent / 'OpenHMI'
    from package_candidate import verify_candidate
    identity = verify_candidate(bundle, archive, True)
    if not (bundle / 'manifest.json').is_file() or 'python-workers-v1' not in json.loads((bundle / 'manifest.json').read_text())['capabilities']:
        raise RuntimeError('Candidate does not advertise Python workers')
    if args.extensions and not CAPABILITIES <= set(json.loads((bundle / 'manifest.json').read_text())['capabilities']):
        raise RuntimeError('Candidate does not advertise worker snapshot/command extensions')
    if executable.parent != bundle:
        from PyInstaller.archive.readers import CArchiveReader
        from windows_standalone_spec import NOTICE_FILES
        reader = CArchiveReader(str(executable))
        entries = {name.replace('\\', '/'): name for name in reader.toc}
        for name in NOTICE_FILES:
            data = reader.extract(entries['notices/' + name])
            assert hashlib.sha256(data).digest() == hashlib.sha256((bundle / name).read_bytes()).digest()
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from openhmi.project_models import Project, default_project
    from openhmi.projects import ProjectStore
    from openhmi.security import Security
    from openhmi.security_routes import SecurityChange
    project = work / 'projects' / 'Fixture.openhmi.sqlite3'; project.parent.mkdir()
    data = default_project().model_dump()
    data['controls'][2]['action'] = 'fixture_crash'
    data['controls'].append({'id': 'probe', 'kind': 'button', 'label': 'Probe worker', 'action': 'fixture_probe'})
    if args.extensions:
        add_project_fixture(data)
    store = ProjectStore(project, initial_project=Project.model_validate(data))
    try:
        security = Security(store)
        security.change(SecurityChange(operation='user', expected_version=security.snapshot()['version'],
                                        name='admin', groups=['Administrators'], password=PASSWORD,
                                        reason='Synthetic packaged worker fixture'), 'test-console')
    finally:
        store.close()
    events = work / 'events.jsonl'; selected = work / 'worker.py'; legacy = work / 'legacy.py'; runtime_pid = work / 'runtime-pid.txt'
    selected.write_text('import json,os,time\nfrom pathlib import Path\n'
                        f'LOG=Path({str(events)!r})\n'
                        'def record(event):\n    with LOG.open("a",encoding="utf-8") as f: f.write(json.dumps({"event":event,"pid":os.getpid(),"monotonic":time.monotonic()})+"\\n")\n'
                        'record("start")\n'
                        'def crash(payload,context):\n    record("call")\n    os._exit(23)\n'
                        'def probe(payload,context):\n    return {"pid":os.getpid(),"user":context["user"]}\n'
                        'def register_worker(r):\n    r.register_action("fixture_crash","Crash fixture",crash)\n    r.register_action("fixture_probe","Probe fixture",probe)\n', encoding='utf-8')
    if args.extensions:
        with selected.open('a', encoding='utf-8') as output:
            output.write(WORKER_SOURCE)
    legacy.write_text('from pathlib import Path\nimport os\ndef register(app):\n'
                      f'    Path({str(runtime_pid)!r}).write_text(str(os.getpid()))\n', encoding='utf-8')
    transport_parent = work / 'transport-parent.json'
    transport_source = append_transport_checks(selected, legacy, transport_parent) if args.transport_check else None
    environment = dict(os.environ)
    environment['PATH'] = str(Path(os.environ['SystemRoot']) / 'System32')
    environment.pop('PYTHONHOME', None); environment.pop('PYTHONPATH', None)
    (project.parent / 'logs').mkdir()
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0)); port = reservation.getsockname()[1]
    before_checks = hashlib.sha256(project.read_bytes()).hexdigest()
    startup_checks = []
    environment['TEMP'] = environment['TMP'] = str(work)
    for mode in ('--self-check', '--preflight'):
        checked = subprocess.run([str(executable), mode, '--project', str(project), '--port', str(port)], env=environment,
                                 capture_output=True, text=True, timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)
        startup_checks.append(dict(mode=mode, exit=checked.returncode, report=json.loads(checked.stdout)))
        assert checked.returncode == 0, startup_checks[-1]
    assert hashlib.sha256(project.read_bytes()).hexdigest() == before_checks
    expected_python = json.loads((bundle / 'manifest.json').read_text(encoding='utf-8'))['python']
    if args.transport_check:
        assert startup_checks[0]['report']['python'] == expected_python
    (work / 'startup-checks.json').write_text(json.dumps(startup_checks, indent=2) + '\n', encoding='utf-8')
    runtime = bundle / 'OpenHMI.exe' if args.managed else executable
    applications = work / 'applications'
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if args.managed:
        for command in [['install', str(archive), '--sha256', digest], ['activate', digest]]:
            result = subprocess.run([str(executable), 'package', '--root', str(applications), *command],
                                    env=environment, capture_output=True, text=True, timeout=60,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode:
                raise RuntimeError('Managed fixture setup failed: ' + result.stderr)
        runtime = applications / 'releases' / digest[:24] / 'OpenHMI' / 'OpenHMI.exe'
    result = run_controller(Path(__file__), work, dict(executable=str(executable), runtime=str(runtime),
                            managed=args.managed, extensions=args.extensions, applications=str(applications), project=str(project), port=port,
                            transport_check=args.transport_check, transport_parent=str(transport_parent),
                            transport_source=transport_source, expected_python=expected_python,
                            events=str(events), legacy=str(legacy), worker=str(selected), runtime_pid=str(runtime_pid),
                            sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
                            worker_sha256=hashlib.sha256(selected.read_bytes()).hexdigest()), timeout=150)
    result['candidate'] = identity
    (work / 'report.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--worker':
        worker(Path(sys.argv[2]))
    else:
        main()
