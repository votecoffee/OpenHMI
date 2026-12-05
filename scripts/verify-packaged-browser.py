"""Bounded headless designer/operator workflows against owned frozen runtimes."""
import argparse
import hashlib
import http.cookiejar
import json
import os
import re
from pathlib import Path
import shutil
import socket
import subprocess
import time
import urllib.request

from package_candidate import verify_candidate

ROOT = Path(__file__).resolve().parents[1]
REHEARSAL_CASES = ('no-code live editing, autosave', 'compact annotations, LED', 'input palette drag',
                   'touch entry, colored lock', 'filtered acknowledgement', 'configure independent')



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--work', type=Path, required=True, help='New owned offline drill folder')
    parser.add_argument('--grep', help='Focused maintained-case recheck; defaults to the six-case rehearsal')
    parser.add_argument('--expected-tests', type=int, default=6)
    args = parser.parse_args()
    try:
        selection = [name for name in REHEARSAL_CASES if not args.grep or re.search(args.grep, name)]
    except re.error as error:
        parser.error(f'Invalid case filter: {error}')
    if not selection or len(selection) != args.expected_tests:
        parser.error('Select only reviewed cases and match --expected-tests to the selected count')
    pattern = '|'.join(re.escape(name) for name in selection)

    package, work = args.package.resolve(), args.work.resolve()
    identity = verify_candidate(package, args.archive, require_clean=True)
    node = shutil.which('node')
    assert node and (ROOT / 'node_modules/@playwright/test/cli.js').is_file(), 'Install contributor browser dependencies first'
    # These selected maintained browser workflows use fixed loopback ports. Do not
    # reuse, terminate or replace any process already owning either port.
    with socket.socket() as first, socket.socket() as second:
        for reservation, port in ((first, 8765), (second, 8766)):
            reservation.bind(('127.0.0.1', port)); reservation.listen()
    work.mkdir(parents=True, exist_ok=False)
    from openhmi.projects import ProjectStore
    from openhmi.security import Security
    from openhmi.security_routes import SecurityChange
    projects = []
    for name in ('public', 'secure'):
        project = work / name / 'Pilot.openhmi.sqlite3'
        project.parent.mkdir()
        store = ProjectStore(project)
        try:
            assert store.snapshot()['active']['connections'] == []
            if name == 'secure':
                security = Security(store)
                security.change(SecurityChange(operation='user', name='admin', groups=['Administrators'],
                    password='SecurityTestOnly-2026!', expected_version=security.snapshot()['version'],
                    reason='Synthetic offline packaged-browser fixture'), 'packaged-browser-fixture')
        finally:
            store.close()
        projects.append(project)
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith('OPENHMI')}
    env.pop('PYTHONHOME', None); env.pop('PYTHONPATH', None)
    runtime_env = {**env, 'PATH': str(Path(os.environ['SystemRoot']) / 'System32')}
    report = {'candidate': identity, 'fixture_plc_connections': 0, 'headless': True, 'screenshots': False,
              'soak': False, 'clean_machine_acceptance': 'not performed', 'project_backups': []}
    children, logs = [], []
    def request(port, path, opener=None, body=None):
        opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))
        data = json.dumps(body).encode() if body is not None else None
        with opener.open(urllib.request.Request(f'http://127.0.0.1:{port}' + path, data,
                         {'Content-Type': 'application/json'}), timeout=10) as response:
            return response.read()
    try:
        for project, port in zip(projects, (8765, 8766)):
            log = (work / f'runtime-{port}.log').open('wb'); logs.append(log)
            child = subprocess.Popen([str(package / 'OpenHMI.exe'), '--project', str(project), '--port', str(port),
                                      '--hold-connections'], cwd=work, env=runtime_env, stdout=log, stderr=log,
                                      creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            children.append(child)
            deadline = time.monotonic() + 60
            while True:
                assert child.poll() is None, f'Frozen runtime exited; inspect {log.name}'
                try:
                    request(port, '/api/security/session'); break
                except OSError:
                    if time.monotonic() >= deadline: raise TimeoutError('Frozen runtime startup exceeded 60 seconds')
                    time.sleep(.25)
        config = {'testDir': str(ROOT / 'tests/browser'), 'workers': 1,
                  'use': {'channel': 'chrome', 'headless': True, 'baseURL': 'http://127.0.0.1:8765',
                          'viewport': {'width': 1440, 'height': 1000}, 'screenshot': 'off', 'video': 'off', 'trace': 'off'}}
        config_path = work / 'playwright.config.mjs'
        config_path.write_text('export default ' + json.dumps(config) + ';\n', encoding='utf-8')
        tests = ['canvas.spec.mjs', 'designer.spec.mjs', 'entry-security.spec.mjs', 'alarm-workflows.spec.mjs', 'trend.spec.mjs']
        report['selection'] = {'grep': pattern, 'expected_tests': args.expected_tests}
        with (work / 'browser-report.json').open('wb') as output, (work / 'browser-stderr.log').open('wb') as error:
            result = subprocess.run([node, str(ROOT / 'node_modules/@playwright/test/cli.js'), 'test',
                '--config', str(config_path), *tests, '--grep', pattern, '--reporter=json',
                '--output', str(work / 'browser-output')], cwd=ROOT, env=env, stdout=output, stderr=error, timeout=900)
        browser = json.loads((work / 'browser-report.json').read_text(encoding='utf-8'))
        report['browser_stats'] = browser['stats']
        assert result.returncode == 0 and browser['stats']['expected'] == args.expected_tests and browser['stats']['unexpected'] == 0
        for project, port in zip(projects, (8765, 8766)):
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            if port == 8766:
                request(port, '/api/security/login', opener, {'name': 'admin', 'password': 'SecurityTestOnly-2026!'})
            state = json.loads(request(port, '/api/project', opener))
            assert state['active']['connections'] == [] and state['draft']['connections'] == []
            data = request(port, '/api/workspace/backup', opener)
            backup = work / f'{project.parent.name}-browser-backup.zip'; backup.write_bytes(data)
            report['project_backups'].append({'file': backup.name, 'sha256': hashlib.sha256(data).hexdigest(),
                'project_id': state['project_id'], 'plc_connections': 0})
    except BaseException as error:
        report['error'] = f'{type(error).__name__}: {error}'
        raise
    finally:
        for child in children:
            if child.poll() is None: child.kill()
            child.wait(timeout=15)
        for log in logs: log.close()
        report['shutdown'] = 'Only owned frozen subprocess handles stopped; graceful console shutdown not exercised'
        (work / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
