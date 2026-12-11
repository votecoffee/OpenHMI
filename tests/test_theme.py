"""Saved presentation contracts through actual callbacks, SQLite and source hashes."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pydantic import ValidationError
from openhmi.project_models import Project, SaveRequest
from openhmi.projects import ProjectStore
from openhmi.project_source import export_source, ProjectSource
from openhmi.project_diff import digest
from openhmi.theme_models import ThemeProfile
from tests.test_frontend_contract import frontend


class ThemeTests(unittest.TestCase):
    def test_defaults_callbacks_and_saved_roundtrip(self):
        project = Project(title='Theme 剂量', controls=[])
        self.assertNotIn('theme', project.model_dump())
        actual = frontend('theme', project=project.model_dump(), edits={
            'Layout density': 'touch', 'Neutral surfaces': 'light', 'Text scale': '1.25', 'Station brand': 'Line 剂量'},
            themes=[None, {'version': 99}, {'version': 1, 'density': 'bad', 'text_scale': 20}, {'version': 1, 'density': 'dense', 'surface': 'unknown'}])
        self.assertEqual(ThemeProfile.model_validate(actual['defaults']), ThemeProfile())
        self.assertEqual(actual['normalized'][0], actual['defaults'])
        self.assertEqual(actual['normalized'][1], actual['defaults'])
        self.assertEqual(actual['normalized'][2], actual['defaults'])
        self.assertEqual(actual['normalized'][3]['density'], 'dense')
        self.assertEqual(actual['normalized'][3]['surface'], 'standard')
        unicode = frontend('theme', project=project.model_dump(), edits={'Station brand': '🔧' * 60})
        self.assertEqual(Project.model_validate(unicode['project']).theme.station_name, '🔧' * 60)
        saved = Project.model_validate(actual['project'])
        self.assertEqual(saved.theme.model_dump(), dict(version=1, density='touch', surface='light', text_scale=1.25, station_name='Line 剂量'))
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'theme.sqlite3'
            store = ProjectStore(path)
            store.save(SaveRequest(project=saved, expected_revision=store.snapshot()['draft_revision']))
            store.close()
            reopened = ProjectStore(path)
            self.assertEqual(reopened.snapshot()['draft']['theme'], saved.theme.model_dump())
            reopened.close()
            self.assertEqual(export_source(path, Path(folder) / 'source').project.theme, saved.theme)

    def test_legacy_base_hash_and_strict_theme_validation(self):
        project = Project(title='Legacy', controls=[])
        legacy = project.model_dump()
        self.assertNotIn('theme', legacy)
        source = ProjectSource(format='openhmi.source', version=2, project_id='a' * 32,
            base_revision=1, base_hash=digest(legacy), project=project, base_project=Project.model_validate(legacy))
        self.assertEqual(source.base_hash, digest(source.base_project.model_dump()))
        legacy['theme'] = dict(version=1, density='dense', text_scale=1.25, station_name='Old station')
        old = ProjectSource.model_validate({**source.model_dump(), 'project': legacy,
            'base_project': legacy, 'base_hash': digest(legacy)})
        self.assertEqual(old.base_hash, digest(old.base_project.model_dump()))
        for patch in [dict(version=2), dict(density='arbitrary'), dict(text_scale=0),
                      dict(text_scale=float('nan')), dict(station_name=''), dict(surface='black'), dict(alarm_color='#000')]:
            with self.assertRaises(ValidationError):
                ThemeProfile.model_validate(patch)
