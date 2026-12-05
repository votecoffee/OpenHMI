"""Verify extracted candidate files and optional archive against one manifest."""
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile


def verify_candidate(package, archive=None, require_clean=False):
    package = Path(package).resolve()
    raw_manifest = (package / 'manifest.json').read_bytes()
    manifest = json.loads(raw_manifest)
    assert manifest['format'] == 'OpenHMI-windows-preview', 'Unsupported package manifest'
    assert re.fullmatch(r'[a-f0-9]{40}|[a-f0-9]{64}', manifest['source_commit']), 'Missing source commit'
    if require_clean:
        assert manifest['source_dirty'] is False, 'Candidate was built from a dirty checkout'
    for name, expected in manifest['files'].items():
        path = package / name
        assert path.resolve().is_relative_to(package), 'Manifest path outside package'
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, f'Package mismatch: {name}'
    identity = {'source_commit': manifest['source_commit'], 'source_dirty': manifest['source_dirty'],
                'manifest_sha256': hashlib.sha256(raw_manifest).hexdigest(),
                'manifest_files_verified': len(manifest['files'])}
    if archive is not None:
        archive = Path(archive).resolve()
        with ZipFile(archive) as zipped:
            files = [entry.filename for entry in zipped.infolist() if not entry.is_dir()]
            expected_names = {'OpenHMI/' + name for name in manifest['files']} | {'OpenHMI/manifest.json'}
            assert len(files) == len(set(files)) and set(files) == expected_names, 'Archive inventory mismatch'
            assert zipped.read('OpenHMI/manifest.json') == raw_manifest, 'Archive manifest mismatch'
            for name, digest in manifest['files'].items():
                assert hashlib.sha256(zipped.read('OpenHMI/' + name)).hexdigest() == digest, f'Archive mismatch: {name}'
        identity.update(archive=archive.name, archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest())
    return identity
