"""Two real local Git clones; source control never contacts or applies an HMI."""
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from openhmi.canvas import CanvasImages
from openhmi.project_source import export_source, json_bytes, read_json, source_diagnostics
from openhmi.server import create_app
from openhmi.source_transfer import prepare_source_request

ROOT = Path(__file__).resolve().parents[1]


class SourceGitTests(unittest.TestCase):
    def git(self, cwd, *args, ok=True, windows_checkout=False):
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_ATTR_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0')
        result = subprocess.run(['git', '-c', f'core.hooksPath={self.empty_hooks}',
            '-c', f'core.attributesFile={self.empty_attributes}', '-c', 'commit.gpgsign=false',
            '-c', 'user.name=Source Fixture', '-c', 'user.email=source-fixture@example.invalid',
            '-c', 'core.autocrlf=' + ('true' if windows_checkout else 'false'),
            '-c', 'protocol.file.allow=always', *args], cwd=cwd, env=env,
            capture_output=True, timeout=30)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr.decode('utf-8', errors='replace'))
        return result

    def cli(self, *args):
        return subprocess.run([sys.executable, '-m', 'openhmi.source_cli', *map(str, args)],
                              cwd=ROOT, capture_output=True, timeout=30)

    def fixture(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.empty_hooks = root / 'empty-hooks'; self.empty_hooks.mkdir()
        self.empty_attributes = root / 'empty-attributes'; self.empty_attributes.write_bytes(b'')
        app = create_app(root / 'fixture.sqlite3', hold_connections=True)
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory = lambda *_: self.fail('Source Git must not acquire PLC data')
        client = TestClient(app); self.addCleanup(client.close)
        raw = BytesIO(); Image.new('RGB', (8, 6), '#888888').save(raw, format='PNG')
        image = CanvasImages(app.state.store).put(raw.getvalue(), 'Git fixture machine')
        current = client.get('/api/project').json()
        saved = client.put('/api/project/draft', json=dict(expected_revision=current['draft_revision'],
            project=dict(title='Git baseline', tags=[dict(name='Dose', type='number', initial=12.5)], controls=[
                dict(kind='numeric', id='value', label='Dose', tag='Dose'),
                dict(kind='led_display', id='led', label='Dose LED', tag='Dose', digits=8),
                dict(kind='image', id='picture', label='Machine', image=image)])))
        self.assertEqual(saved.status_code, 200, saved.text)
        seed = root / 'seed'
        source = export_source(root / 'fixture.sqlite3', seed)
        # This is an author-owned rule, outside the exporter defaults. Python
        # formatting policy belongs to the author, not the HMI source writer.
        with (seed / '.gitattributes').open('ab') as stream:
            stream.write(b'/handlers.py -text\n')
        python = b'# Author-owned exact CRLF bytes\r\nraise RuntimeError("never execute source handlers")\r\n'
        (seed / 'handlers.py').write_bytes(python)
        self.git(seed, 'init', '--initial-branch=main')
        self.git(seed, 'add', '.')
        self.git(seed, 'commit', '-m', 'Synthetic source baseline')
        remote = root / 'local-origin.git'
        self.git(root, 'clone', '--bare', str(seed), str(remote))
        first, second = root / 'first', root / 'second'
        self.git(root, 'clone', str(remote), str(first))
        self.git(root, 'clone', str(remote), str(second))
        return root, app, client, source, remote, first, second, python

    def change(self, checkout, edit, message):
        path = checkout / 'project.openhmi.json'
        data = read_json(path.read_bytes())
        edit(data['project'])
        path.write_bytes(json_bytes(data))
        self.git(checkout, 'add', 'project.openhmi.json')
        self.git(checkout, 'commit', '-m', message)

    def assert_source_only(self, app, state, driver):
        self.assertEqual(app.state.store.snapshot(), state)
        self.assertEqual(app.state.driver.project, driver)
        self.assertTrue(app.state.driver.plc_hold)
        self.assertEqual(app.state.activity.query()['items'], [])

    def test_independent_edits_merge_clean_clone_reproduces_and_only_explicit_stage_changes_draft(self):
        root, app, client, source, remote, first, second, python = self.fixture()
        state, driver = app.state.store.snapshot(), deepcopy(app.state.driver.project)
        self.change(first, lambda project: project.update(title='Engineer A title'), 'Independent title')
        self.git(first, 'push', 'origin', 'main')
        self.change(second, lambda project: project['controls'][1].update(unit='毫米'), 'Independent units')
        self.git(second, 'fetch', 'origin')
        self.git(second, 'merge', '--no-edit', 'origin/main')
        checked = self.cli('validate', second)
        self.assertEqual(checked.returncode, 0, checked.stderr.decode())
        self.assertTrue(json.loads(checked.stdout)['valid'])
        self.git(second, 'push', 'origin', 'main')
        clean = root / 'clean-checkout'
        self.git(root, 'clone', str(remote), str(clean), windows_checkout=True)
        # Attribute policy overrides Windows autocrlf for the manifest and assets.
        for relative in ['project.openhmi.json', *[asset.path for asset in source.assets.values()], '.gitattributes', 'handlers.py']:
            self.assertEqual((clean / relative).read_bytes(), (second / relative).read_bytes())
        self.assertEqual((clean / 'handlers.py').read_bytes(), python)
        self.assertEqual(self.git(clean, 'status', '--porcelain').stdout, b'')
        self.assertEqual(self.cli('validate', clean).returncode, 0)
        self.assertFalse(list(clean.rglob('*.sqlite3')))
        merged = read_json((clean / 'project.openhmi.json').read_bytes())
        self.assertEqual(merged['project']['title'], 'Engineer A title')
        self.assertEqual(merged['project']['controls'][1]['unit'], '毫米')
        self.assertEqual(merged['project_id'], source.project_id)
        self.assertEqual([c['id'] for c in merged['project']['controls']], [c.id for c in source.project.controls])
        self.assert_source_only(app, state, driver)
        request = prepare_source_request(clean, app.state.project_instance, 'Reviewed merged Git source').model_dump()
        preview = client.post('/api/project/source/preview', json=request)
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assert_source_only(app, state, driver)
        with patch.object(app.state.driver, 'configure', side_effect=AssertionError('No Apply')):
            staged = client.post('/api/project/source/stage', json=request)
        self.assertEqual(staged.status_code, 200, staged.text)
        after = app.state.store.snapshot()
        self.assertEqual(after['draft']['title'], 'Engineer A title')
        self.assertEqual(after['draft']['controls'][1]['unit'], '毫米')
        self.assertEqual(after['active'], state['active'])
        self.assertEqual(after['active_revision'], state['active_revision'])
        self.assertEqual(app.state.driver.project, driver)
        self.assertTrue(app.state.driver.plc_hold)

    def test_overlap_preserves_git_stages_and_last_valid_request_until_manual_resolution(self):
        root, app, _, _, _, first, second, python = self.fixture()
        state, driver = app.state.store.snapshot(), deepcopy(app.state.driver.project)
        self.change(first, lambda project: project['controls'][0].update(label='Engineer A label'), 'Conflicting A label')
        self.git(first, 'push', 'origin', 'main')
        self.change(second, lambda project: project['controls'][0].update(label='Engineer B label'), 'Conflicting B label')
        request_file = root / 'last-valid-request.json'
        args = ('prepare', second, '--project-instance', app.state.project_instance,
                '--reason', 'Review B before merge', '--output', request_file)
        self.assertEqual(self.cli(*args).returncode, 0)
        previous_request = request_file.read_bytes()
        self.git(second, 'fetch', 'origin')
        conflict = self.git(second, 'merge', '--no-edit', 'origin/main', ok=False)
        self.assertEqual(conflict.returncode, 1)
        stages = {name: self.git(second, 'show', f':{number}:project.openhmi.json').stdout
                  for name, number in [('base', 1), ('local', 2), ('incoming', 3)]}
        self.assertEqual(read_json(stages['local'])['project']['controls'][0]['label'], 'Engineer B label')
        self.assertEqual(read_json(stages['incoming'])['project']['controls'][0]['label'], 'Engineer A label')
        # Preserve both versions outside the checkout before resolving anything.
        for name, data in stages.items():
            (root / f'{name}.json').write_bytes(data)
        conflicted = (second / 'project.openhmi.json').read_bytes()
        report = source_diagnostics(second)
        self.assertFalse(report['valid'])
        self.assertEqual(report['diagnostics'][0]['code'], 'source.conflict')
        self.assertGreater(report['diagnostics'][0]['line'], 0)
        self.assertEqual(report['diagnostics'][0]['column'], 1)
        invalid = self.cli('validate', second)
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(json.loads(invalid.stdout)['diagnostics'][0]['code'], 'source.conflict')
        self.assertEqual(self.cli(*args).returncode, 1)
        self.assertEqual(request_file.read_bytes(), previous_request)
        self.assertEqual((second / 'project.openhmi.json').read_bytes(), conflicted)
        self.assertEqual((second / 'handlers.py').read_bytes(), python)
        self.assert_source_only(app, state, driver)
        resolution = read_json(stages['local'])
        resolution['project']['controls'][0]['label'] = 'Reviewed A + B resolution'
        (second / 'project.openhmi.json').write_bytes(json_bytes(resolution))
        self.git(second, 'add', 'project.openhmi.json')
        self.git(second, 'commit', '-m', 'Explicitly reviewed conflict resolution')
        self.assertTrue(source_diagnostics(second)['valid'])
        self.assertEqual(self.git(second, 'status', '--porcelain').stdout, b'')
        self.assert_source_only(app, state, driver)
