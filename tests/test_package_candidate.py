"""Candidate admission binds archive bytes, extracted files and clean source."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from scripts.package_candidate import verify_candidate


class PackageCandidateTests(unittest.TestCase):
    def fixture(self, dirty=False):
        root = Path(self.enterContext(TemporaryDirectory()))
        package = root / 'OpenHMI'; package.mkdir()
        (package / 'OpenHMI.exe').write_bytes(b'Offline executable fixture')
        manifest = {'format': 'OpenHMI-windows-preview', 'source_commit': 'a' * 40, 'source_dirty': dirty,
                    'files': {'OpenHMI.exe': hashlib.sha256((package / 'OpenHMI.exe').read_bytes()).hexdigest()}}
        (package / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        return root, package

    def archive(self, root, package, replacement=None):
        target = root / 'candidate.zip'
        with ZipFile(target, 'w') as zipped:
            for path in package.iterdir():
                data = replacement if replacement and path.name == 'OpenHMI.exe' else path.read_bytes()
                zipped.writestr('OpenHMI/' + path.name, data)
        return target

    def test_matching_archive_and_extraction_record_source_and_archive_identity(self):
        root, package = self.fixture()
        archive = self.archive(root, package)
        identity = verify_candidate(package, archive, require_clean=True)
        self.assertEqual(identity['source_commit'], 'a' * 40)
        self.assertEqual(identity['archive_sha256'], hashlib.sha256(archive.read_bytes()).hexdigest())
        self.assertEqual(identity['manifest_files_verified'], 1)

    def test_different_archive_payload_cannot_reuse_a_valid_manifest(self):
        root, package = self.fixture()
        archive = self.archive(root, package, replacement=b'Different executable')
        with self.assertRaisesRegex(AssertionError, 'Archive mismatch'):
            verify_candidate(package, archive, require_clean=True)

    def test_dirty_candidate_and_modified_extraction_are_rejected(self):
        _, package = self.fixture(dirty=True)
        with self.assertRaisesRegex(AssertionError, 'dirty checkout'):
            verify_candidate(package, require_clean=True)
        (package / 'OpenHMI.exe').write_bytes(b'Modified executable')
        with self.assertRaisesRegex(AssertionError, 'Package mismatch'):
            verify_candidate(package)

    def test_foreign_archive_inventory_and_manifest_paths_are_rejected(self):
        root, package = self.fixture()
        archive = self.archive(root, package)
        with ZipFile(archive, 'a') as zipped: zipped.writestr('OpenHMI/unknown.dll', b'Unexpected')
        with self.assertRaisesRegex(AssertionError, 'inventory mismatch'):
            verify_candidate(package, archive)
        manifest = json.loads((package / 'manifest.json').read_text(encoding='utf-8'))
        manifest['files'] = {'../outside': '0' * 64}
        (package / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'outside package'):
            verify_candidate(package)
