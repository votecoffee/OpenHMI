"""Bounded real-console stop drills against an installed frozen offline candidate."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request

from windows_console_drill import OwnedJob, api, check, console_processes, runtime_handle


def request(port, path, data=None, method=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    body = json.dumps(data).encode() if data is not None else None
    with opener.open(urllib.request.Request(f'http://127.0.0.1:{port}' + path, body,
                     {'Content-Type': 'application/json'}, method=method), timeout=3) as response:
        return json.load(response)


def worker(path):
    config = json.loads(path.read_text(encoding='utf-8')); work = path.parent
    kernel = api(); manager = None; handle = None
    report = {'case': config['case'], 'signal': 'CTRL_C_EVENT', 'isolated_hidden_console': True}
    try:
        deadline = time.monotonic() + 15
        while not (work / 'job-assigned').exists():
            if time.monotonic() >= deadline: raise TimeoutError('Parent did not assign owned job')
            time.sleep(.05)
        check(kernel.SetConsoleCtrlHandler(None, False))
        arguments = [config['manager'], 'package', '--root', config['applications'], 'launch',
            '--project', config['project'], '--port', str(config['port']), '--handlers', config['handler'],
            '--shutdown-timeout', str(config['timeout']), '--watchdog-restarts', '1']
        with (work / 'managed-runtime.log').open('wb') as log:
            manager = subprocess.Popen(arguments, cwd=work, stdout=log, stderr=log)
            # The already-created manager retains normal Ctrl+C inheritance for
            # its runtime. Ignore the later broadcast only in this controller.
            check(kernel.SetConsoleCtrlHandler(None, True))
            deadline = time.monotonic() + 60
            while True:
                if manager.poll() is not None: raise RuntimeError('Managed runtime exited before readiness')
                try:
                    state = request(config['port'], '/api/project')
                    if Path(config['marker']).exists(): break
                except OSError: pass
                if time.monotonic() >= deadline: raise TimeoutError('Managed runtime startup exceeded 60 seconds')
                time.sleep(.1)
            assert state['active']['connections'] == [] and state['draft']['connections'] == []
            report['project_state_at_start'] = {'title': state['active']['title'], 'active_revision': state['active_revision']}
            if config.get('expected_state'):
                assert report['project_state_at_start'] == config['expected_state'], 'Forced-stop project state was not preserved'
            state['draft']['title'] = 'Managed offline ' + config['case']
            saved = request(config['port'], '/api/project/draft', {'expected_revision': state['draft_revision'],
                            'project': state['draft']}, 'PUT')
            applied = request(config['port'], '/api/project/apply', {'expected_revision': saved['draft_revision']}, 'POST')
            report['applied_project_state'] = {'title': applied['active']['title'], 'active_revision': applied['active_revision']}
            pid = int(Path(config['marker']).read_text()); handle = runtime_handle(kernel, pid, Path(config['runtime']))
            if config.get('rollback'):
                changed = subprocess.run([config['manager'], 'package', '--root', config['applications'], 'activate', config['rollback']],
                    cwd=work, capture_output=True, text=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
                assert changed.returncode == 0, changed.stderr
                assert request(config['port'], '/api/project')['project_instance'] == state['project_instance']
                assert kernel.WaitForSingleObject(handle, 0) == 258
                report['selection_change_kept_runtime_running'] = True
            clients = console_processes(kernel)
            expected = {os.getpid(), manager.pid, pid}
            assert clients == expected, f'Refusing to signal unexpected console clients: {clients} != {expected}'
            report['console_clients_verified'] = sorted(clients)
            started = time.monotonic(); check(kernel.GenerateConsoleCtrlEvent(0, 0))
            code = manager.wait(timeout=config['timeout'] + 10)
            report.update(manager_exit=code, shutdown_seconds=time.monotonic() - started,
                          runtime_exited=kernel.WaitForSingleObject(handle, 5000) == 0)
            assert report['runtime_exited'] and code == config['expected_exit'], report
            if code == 124:
                assert Path(config['stalled']).exists(), 'Forced-stop fixture never entered shutdown'
                assert report['shutdown_seconds'] >= config['timeout']
        text = (work / 'managed-runtime.log').read_text(encoding='utf-8')
        assert 'Recovery 1/' not in text, 'Operator stop must not restart the runtime'
        if code == 0: assert 'Application shutdown complete' in text
        else: assert 'exceeded the' in text
        report['watchdog_did_not_restart_after_operator_stop'] = True
    except BaseException as error:
        report['error'] = f'{type(error).__name__}: {error}'; raise
    finally:
        if handle: kernel.CloseHandle(handle)
        (work / 'worker-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


def run_case(manager, applications, runtime, project, work, name, forced=False, rollback=None, expected_state=None):
    work.mkdir(parents=True, exist_ok=False)
    marker, stalled = work / 'runtime-pid', work / 'shutdown-entered'
    handler = work / 'fixture-handler.py'
    handler.write_text('import asyncio, os\nfrom pathlib import Path\n'
        'def register(application):\n'
        f'    Path({str(marker)!r}).write_text(str(os.getpid()))\n' + ('' if not forced else
        '    from openhmi.workspace import ProjectWorkspace\n'
        '    original = ProjectWorkspace.__call__\n'
        '    async def stalled_call(self, scope, receive, send):\n'
        '        async def controlled_receive():\n'
        '            message = await receive()\n'
        '            if message["type"] == "lifespan.shutdown":\n'
        f'                Path({str(stalled)!r}).touch()\n'
        '                await asyncio.sleep(60)\n'
        '            return message\n'
        '        return await original(self, scope, controlled_receive, send)\n'
        '    ProjectWorkspace.__call__ = stalled_call\n'), encoding='utf-8')
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0)); port = reservation.getsockname()[1]
    config = {'manager': str(manager), 'applications': str(applications), 'runtime': str(runtime),
              'project': str(project), 'port': port, 'handler': str(handler), 'marker': str(marker),
              'stalled': str(stalled), 'timeout': 2 if forced else 5, 'expected_exit': 124 if forced else 0,
              'case': name, 'rollback': rollback, 'expected_state': expected_state}
    job_file = work / 'job.json'; job_file.write_text(json.dumps(config), encoding='utf-8')
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith('OPENHMI')}
    env['PATH'] = str(Path(os.environ['SystemRoot']) / 'System32')
    env.pop('PYTHONHOME', None); env.pop('PYTHONPATH', None)
    startup = subprocess.STARTUPINFO(); startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW; startup.wShowWindow = 0
    scope = OwnedJob(); child = None
    try:
        with (work / 'controller.log').open('wb') as log:
            child = subprocess.Popen([getattr(sys, '_base_executable', sys.executable), str(Path(__file__).resolve()), '--worker', str(job_file)],
                cwd=work, env=env, stdout=log, stderr=log, creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup)
            scope.assign(child); (work / 'job-assigned').touch()
            code = child.wait(timeout=90)
        report = json.loads((work / 'worker-report.json').read_text(encoding='utf-8'))
        deadline = time.monotonic() + 3
        while scope.active() and time.monotonic() < deadline: time.sleep(.05)
        report['owned_job_active_after_exit'] = scope.active()
        (work / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        assert code == 0 and report['owned_job_active_after_exit'] == 0, report
        return report
    finally:
        scope.close()  # Failure cleanup is confined to this assigned process tree.
        if child is not None:
            if child.poll() is None: child.kill()
            child.wait(timeout=15)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--manager', type=Path)
    parser.add_argument('--applications', type=Path)
    parser.add_argument('--release')
    parser.add_argument('--rollback')
    parser.add_argument('--work', type=Path)
    args = parser.parse_args()
    if sys.platform != 'win32': parser.error('Windows is required')
    if args.worker: worker(args.worker.resolve()); return
    if not all((args.manager, args.applications, args.release, args.rollback, args.work)):
        parser.error('Supply manager, applications, release, rollback and new work paths')
    from openhmi.package_manager import Packages
    from openhmi.projects import ProjectStore
    manager, applications, work = args.manager.resolve(), args.applications.resolve(), args.work.resolve()
    if work.is_relative_to(applications) or applications.is_relative_to(work):
        parser.error('Drill work and installed applications must be separate directories')
    work.mkdir(parents=True, exist_ok=False)
    packages = Packages(applications)
    packages.verify(args.release); packages.verify(args.rollback); packages.activate(args.release)
    runtime = packages.release(args.release) / 'OpenHMI/OpenHMI.exe'
    libraries = work / 'projects'; libraries.mkdir()
    projects = [libraries / 'Graceful' / 'Pilot.openhmi.sqlite3', libraries / 'Forced' / 'Pilot.openhmi.sqlite3']
    for project in projects:
        project.parent.mkdir()
        store = ProjectStore(project)
        try: assert store.snapshot()['active']['connections'] == []
        finally: store.close()
    report = {'release': args.release, 'rollback': args.rollback, 'plc_connections': 0, 'soak': False, 'cases': []}
    try:
        report['cases'].append(run_case(manager, applications, runtime, projects[0], work / 'graceful', 'graceful', rollback=args.rollback))
        old_check = subprocess.run([str(manager), 'package', '--root', str(applications), 'launch', '--self-check'],
            capture_output=True, text=True, timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)
        assert old_check.returncode == 0 and json.loads(old_check.stdout)['frozen']
        assert packages.current()['release'] == args.rollback
        packages.activate(args.release)
        report['cases'].append(run_case(manager, applications, runtime, projects[1], work / 'forced', 'forced', forced=True))
        report['cases'].append(run_case(manager, applications, runtime, projects[1], work / 'reopen', 'reopen-after-forced', expected_state=report['cases'][-1]['applied_project_state']))
        for project in projects:
            store = ProjectStore(project)
            try:
                assert store._db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
                assert store.snapshot()['active']['title'].startswith('Managed offline')
            finally: store.close()
        report['project_integrity_after_stops'] = True
    finally:
        (work / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
