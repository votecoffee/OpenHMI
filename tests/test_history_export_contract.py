"""Historian panel uses real saved settings without importing PLC engineering UI."""
from html.parser import HTMLParser
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class Elements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.elements = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class HistoryExportContractTests(unittest.TestCase):
    def test_saved_history_settings_and_independent_initial_panel(self):
        project = Project.model_validate(dict(title='History', controls=[], historian=dict(tags=[
            dict(tag='Tank.Level', sample_ms=250, deadband=0),
            dict(tag='MotorRunning', sample_ms=1000, deadband=0, mode='change'),
        ])))
        result = frontend('history_export', project=project.model_dump(), projectInstance='a' * 32)
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertIn('Include Tank.Level', result['html'])
        self.assertIn('Include MotorRunning', result['html'])
        self.assertNotIn('Add history tags and apply', result['html'])
        elements = Elements(result['html']).elements
        submit = [attrs for tag, attrs in elements if tag == 'button' and attrs.get('type') == 'submit']
        self.assertEqual(len(submit), 1)
        self.assertIn('disabled', submit[0])
        self.assertEqual(sum(tag == 'input' and attrs.get('type') == 'checkbox' for tag, attrs in elements), 3)
        for forbidden in ('engineering.jsx', 'engineering-api.mjs', 'canvas.jsx', 'runtime-api.mjs'):
            self.assertFalse(any(path.endswith('/' + forbidden) for path in result['dependencies']), forbidden)
        self.assertTrue(any(path.endswith('/history-api.mjs') for path in result['dependencies']))

    def test_empty_history_retains_search_and_recording_guidance(self):
        result = frontend('history_export', project=Project(title='Empty', controls=[]).model_dump(), projectInstance='b' * 32)
        self.assertIn('Add history tags and apply the draft', result['html'])
        self.assertIn('Find recorded tags', result['html'])
        self.assertNotIn('Include ', result['html'])
