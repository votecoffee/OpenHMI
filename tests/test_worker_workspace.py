"""Startup-only worker selection and non-executing, versioned backup round trips."""

from contextlib import nullcontext
from io import BytesIO, StringIO
from contextlib import redirect_stderr
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from fastapi.testclient import TestClient

from openhmi import launcher, workspace_publication
from openhmi.workspace import ProjectWorkspace
from tests.test_frontend_contract import frontend


class WorkerWorkspaceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.marker = self.root / 'loaded.txt'
        self.worker = self.root / 'worker.py'
        self.worker.write_text('from pathlib import Path\n'
                               f'Path({str(self.marker)!r}).write_text("loaded")\n'
                               'def echo(payload, context):\n    return context\n'
                               'def register_worker(r):\n    r.register_action("worker_echo", "Echo", echo)\n', encoding='utf-8')

    def workspace(self, **options):
        workspace = ProjectWorkspace(self.root / 'Original.openhmi.sqlite3', worker_handlers=self.worker, **options)
        workspace.current.state.driver.factory = lambda *_: self.fail('No PLC access')
        return workspace

    def unpack(self, data):
        with zipfile.ZipFile(BytesIO(data)) as archive:
            return {name: archive.read(name) for name in archive.namelist()}

    def repack(self, files):
        stream = BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        return stream.getvalue()

    def test_worker_backup_round_trip_and_switch_never_autoloads_code(self):
        workspace = self.workspace(worker_timeout=0.5)
        original = workspace.current
        with TestClient(workspace) as client:
            scripts = original.state.application.script_actions
            self.assertEqual(scripts.host.call_timeout, 0.5)
            self.assertTrue(client.get('/api/workspace').json()['handlers'])
            self.assertTrue(self.marker.exists())
            state = client.get('/api/project').json()
            state['draft']['controls'][2]['action'] = 'worker_echo'
            saved = client.put('/api/project/draft', json={'expected_revision': state['draft_revision'], 'project': state['draft']})
            saved.raise_for_status()
            client.post('/api/project/apply', json={'expected_revision': saved.json()['draft_revision']}).raise_for_status()
            response = client.get('/api/workspace/backup')
            response.raise_for_status()
            files = self.unpack(response.content)
            self.assertEqual(json.loads(files['manifest.json'])['version'], 2)
            self.assertEqual(files['worker-handlers.py'], self.worker.read_bytes())
            self.assertEqual(frontend('workspace_backup', zips=[list(response.content)])['valid'], [True])
            self.marker.unlink()
            imported = client.post('/api/workspace/import?name=Restored', content=response.content)
            imported.raise_for_status()
            self.assertTrue(imported.json()['handlers_saved_for_review'])
            target = workspace.target('Restored')
            self.assertEqual(target.with_suffix('.worker-handlers.py').read_bytes(), self.worker.read_bytes())
            self.assertFalse(self.marker.exists())
            client.post('/api/workspace/open', json={'file': target.name}).raise_for_status()
            self.assertEqual(scripts.status()['phase'], 'closed')
            self.assertIsNone(scripts.host._process)
            self.assertIsNone(workspace.worker_handlers)
            self.assertIsNone(workspace.current.state.application.script_actions)
            self.assertFalse(client.get('/api/workspace').json()['handlers'])
            self.assertTrue(client.get('/api/tags').json()['plc_hold'])
            # Re-export preserves the review copy even while it is inactive.
            exported = client.get('/api/workspace/backup')
            self.assertEqual(self.unpack(exported.content)['worker-handlers.py'], self.worker.read_bytes())
            state = client.get('/api/project').json()
            # This screen needs the custom action. Apply cannot accept it until
            # the reviewed module is explicitly selected on a subsequent launch.
            self.assertEqual(client.post('/api/project/apply', json={'expected_revision': state['draft_revision']}).status_code, 422)
            self.assertIsNone(workspace.current.state.application.script_actions)
            client.post('/api/workspace/open', json={'file': 'Original.openhmi.sqlite3'}).raise_for_status()
            self.assertFalse(self.marker.exists())
            self.assertNotIn('worker_echo', {item['name'] for item in client.get('/api/catalog').json()['actions']})
        reviewed = ProjectWorkspace(target, worker_handlers=target.with_suffix('.worker-handlers.py'))
        reviewed.current.state.driver.factory = lambda *_: self.fail('No PLC access')
        with TestClient(reviewed) as client:
            self.assertTrue(self.marker.exists())
            self.assertTrue(client.get('/api/tags').json()['plc_hold'])
            self.assertIn('worker_echo', {item['name'] for item in client.get('/api/catalog').json()['actions']})
            state = client.get('/api/project').json()
            client.post('/api/project/apply', json={'expected_revision': state['draft_revision']}).raise_for_status()
            self.assertFalse(client.get('/api/tags').json()['plc_hold'])

    def test_five_entry_backup_with_both_interfaces_and_accounts_passes_browser_guard(self):
        legacy = self.root / 'legacy.py'
        legacy.write_text('def register(app):\n    app.register_action("local_action", "Local", lambda app: None)\n', encoding='utf-8')
        workspace = self.workspace(handlers=legacy, recipe_users={'users': []})
        with TestClient(workspace) as client:
            response = client.get('/api/workspace/backup')
            files = self.unpack(response.content)
            self.assertEqual(len(files), 5)
            self.assertIn('handlers.py', files)
            result = frontend('workspace_backup', zips=[list(response.content)],
                              projectInstance=workspace.current.state.project_instance,
                              replies=[dict(status=200, headers=dict(response.headers), bytes=list(response.content))])
            self.assertEqual(result['valid'], [True])
            self.assertEqual(bytes(result['results'][0]['bytes']), response.content)
            restored = client.post('/api/workspace/import?name=Both', content=response.content)
            restored.raise_for_status()
            self.assertEqual(workspace.target('Both').with_suffix('.handlers.py').read_bytes(), legacy.read_bytes())

    def test_version_mismatch_and_checksum_failure_leave_no_published_files(self):
        workspace = self.workspace()
        with TestClient(workspace) as client:
            original = self.unpack(client.get('/api/workspace/backup').content)
            for index, (version, remove, corrupt) in enumerate([(1, False, False), (2, True, False),
                                                              (True, False, False), (3, False, False),
                                                              (2, False, True)]):
                files = dict(original)
                manifest = json.loads(files['manifest.json'])
                manifest['version'] = version
                if remove:
                    files.pop('worker-handlers.py')
                    manifest['files'].pop('worker-handlers.py')
                if corrupt:
                    files['worker-handlers.py'] += b'\n# changed'
                files['manifest.json'] = json.dumps(manifest).encode()
                name = 'Rejected' + str(index)
                response = client.post('/api/workspace/import?name=' + name, content=self.repack(files))
                self.assertEqual(response.status_code, 422, response.text)
                self.assertFalse(workspace.target(name).exists())
                self.assertFalse(any(path.exists() for path in workspace_publication.companion_paths(workspace.target(name))))

    def test_reserved_worker_companion_prevents_replace_and_failed_publication_rolls_back(self):
        workspace = self.workspace()
        with TestClient(workspace) as client:
            backup = client.get('/api/workspace/backup').content
            target = workspace.target('Existing')
            companion = target.with_suffix('.worker-handlers.py')
            companion.write_bytes(b'Preserve reviewed material')
            self.assertEqual(client.post('/api/workspace/import?name=Existing', content=backup).status_code, 409)
            self.assertEqual(companion.read_bytes(), b'Preserve reviewed material')
            publish = workspace_publication._publish_file
            def fail(source, destination):
                if destination == workspace.target('Failed'):
                    raise OSError('Controlled final database publication failure')
                return publish(source, destination)
            with patch.object(workspace_publication, '_publish_file', side_effect=fail), self.assertLogs(level='ERROR'):
                self.assertEqual(client.post('/api/workspace/import?name=Failed', content=backup).status_code, 503)
            self.assertFalse(any(path.exists() for path in workspace_publication.companion_paths(workspace.target('Failed'))))

    def test_review_link_is_not_read_during_export(self):
        workspace = ProjectWorkspace(self.root / 'Original.openhmi.sqlite3', hold_connections=True)
        review = workspace.path.with_suffix('.worker-handlers.py')
        is_symlink, read_bytes = Path.is_symlink, Path.read_bytes
        def link(path):
            return True if path == review else is_symlink(path)
        def read(path):
            self.assertNotEqual(path, review, 'Export must not read the review link target')
            return read_bytes(path)
        with TestClient(workspace) as client, patch.object(Path, 'is_symlink', new=link), \
                patch.object(Path, 'read_bytes', new=read):
            response = client.get('/api/workspace/backup')
        self.assertEqual(response.status_code, 409)

    def test_worker_source_respects_remaining_backup_budget(self):
        workspace = self.workspace()
        with TestClient(workspace) as client:
            files = self.unpack(client.get('/api/workspace/backup').content)
            budget = len(files['project.sqlite3']) + 8192 + 16
            with patch('openhmi.workspace.MAX_BACKUP', budget):
                response = client.get('/api/workspace/backup')
            self.assertEqual(response.status_code, 413)
            self.assertIn('Worker source', response.json()['detail'])
            self.assertEqual(client.get('/api/python-worker').json()['phase'], 'ready')

    def test_failed_project_switch_preserves_selected_worker_and_ownership(self):
        workspace = self.workspace()
        with TestClient(workspace) as client:
            workspace.create('Candidate', 'Candidate')
            current = workspace.current
            scripts = current.state.application.script_actions
            with patch.object(workspace, '_app', side_effect=RuntimeError('Controlled candidate failure')), self.assertLogs(level='ERROR'):
                response = client.post('/api/workspace/open', json={'file': 'Candidate.openhmi.sqlite3'})
            self.assertEqual(response.status_code, 503)
            self.assertIs(workspace.current, current)
            self.assertEqual(workspace.worker_handlers, self.worker)
            self.assertEqual(scripts.status()['phase'], 'ready')
            self.assertEqual(scripts.status()['attempts'], 1)

    def test_recovery_omits_explicit_modules_and_persistent_hold_never_selects_review_files(self):
        for persistent in (False, True):
            folder = self.root / str(persistent)
            folder.mkdir()
            path = folder / 'Held.openhmi.sqlite3'
            if persistent:
                path.with_suffix('.hold').write_text('Imported project hold')
            if persistent:
                path.with_suffix('.worker-handlers.py').write_bytes(self.worker.read_bytes())
            workspace = ProjectWorkspace(path, handlers=None if persistent else self.worker,
                                         worker_handlers=None if persistent else self.worker,
                                         hold_connections=not persistent)
            with TestClient(workspace) as client:
                self.assertFalse(self.marker.exists())
                self.assertIsNone(workspace.handlers)
                self.assertIsNone(workspace.worker_handlers)
                self.assertEqual(client.get('/api/python-worker').status_code, 404)

    def test_source_launcher_forwards_options_and_recovery_omits_them(self):
        for held in (False, True):
            captured = []
            def server(config):
                def run(**kwargs):
                    workspace = config.app
                    captured.append(workspace)
                    with TestClient(workspace) as client:
                        self.assertEqual(client.get('/api/python-worker').status_code, 404 if held else 200)
                return SimpleNamespace(started=True, run=run)
            args = ['--project', str(self.root / str(held) / 'Project.sqlite3'),
                    '--worker-handlers', str(self.worker), '--worker-timeout', '0.75']
            if held:
                args += ['--hold-connections', '--handlers', str(self.worker)]
            with patch.object(launcher, 'bind_loopback', return_value=nullcontext(None)), \
                 patch.object(launcher, 'self_check'), patch('logging.config.dictConfig'), \
                 patch('uvicorn.Server', side_effect=server):
                launcher.main(args)
            self.assertEqual(captured[0].worker_handlers, None if held else self.worker)
            if not held:
                self.assertEqual(captured[0].worker_timeout, 0.75)

    def test_invalid_timeout_and_frozen_self_check_do_not_create_project_data(self):
        project = self.root / 'Absent' / 'Project.sqlite3'
        for value in ('0', '301', 'nan', 'inf'):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as caught:
                launcher.main(['--project', str(project), '--worker-timeout', value])
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(project.parent.exists())
        from contextlib import redirect_stdout
        with patch('sys.frozen', True, create=True), patch.object(launcher, 'self_check', return_value={'frozen': True}), redirect_stdout(StringIO()):
            launcher.main(['--project', str(project), '--worker-handlers', str(self.worker), '--self-check'])
        self.assertFalse(project.parent.exists())


if __name__ == '__main__':
    unittest.main()
