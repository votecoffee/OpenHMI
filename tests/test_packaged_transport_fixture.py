"""Fixture composition preserves user callbacks; strict acceptance rejects drift."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.packaged_transport_fixture import append_transport_checks, verify_transport_report


class PackagedTransportFixtureTests(unittest.TestCase):
    def test_generated_fixtures_preserve_original_probe_and_register(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            worker, legacy, report = root / 'worker.py', root / 'legacy.py', root / 'transport.json'
            worker.write_text("def probe(payload, context):\n    return {'pid': 7, 'user': context['user']}\n", encoding='utf-8')
            legacy.write_text("def register(app):\n    app.append('registered')\n", encoding='utf-8')
            identity = append_transport_checks(worker, legacy, report)
            namespace = {'__name__': 'test_worker_fixture'}
            exec(compile(worker.read_text(encoding='utf-8'), str(worker), 'exec'), namespace)
            result = namespace['probe']({}, {'user': 'fixture'})
            self.assertEqual((result['pid'], result['user']), (7, 'fixture'))
            self.assertEqual(result['transport_cleanup']['probe_source_sha256'], identity)
            self.assertFalse(result['transport_cleanup']['frozen'])
            namespace = {'__name__': 'test_parent_fixture'}
            exec(compile(legacy.read_text(encoding='utf-8'), str(legacy), 'exec'), namespace)
            registered = []
            namespace['register'](registered)
            self.assertEqual(registered, ['registered'])
            self.assertEqual(json.loads(report.read_text(encoding='utf-8'))['probe_source_sha256'], identity)

    def test_acceptance_requires_frozen_version_source_and_complete_cleanup(self):
        good = dict(frozen=True, ok=True, python='3.14.11 fixture', probe_source_sha256='source', cases=[
            dict(synthetic_shutdown_reset=reset, error=None, socket_cleared=True, server_detached=True, marked_lost=True)
            for reset in (False, True)])
        verify_transport_report(good, '3.14.11', 'source')
        for key, value in (('frozen', False), ('ok', False), ('python', '3.14.3 fixture'), ('probe_source_sha256', 'other')):
            bad = {**deepcopy(good), key: value}
            with self.subTest(field=key), self.assertRaises(AssertionError):
                verify_transport_report(bad, '3.14.11', 'source')
        bad = deepcopy(good); bad['cases'][1]['socket_cleared'] = False
        with self.assertRaises(AssertionError):
            verify_transport_report(bad, '3.14.11', 'source')
