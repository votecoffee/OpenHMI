"""Document/static HTTP contract; no lifespan, worker scheduling or PLC access."""
from pathlib import Path
import unittest
from unittest.mock import Mock

from fastapi.testclient import TestClient
from openhmi.server import create_app


PAGES = ['/', '/runtime', '/alarms', '/recipes', '/recipe-editor', '/security', '/projects',
         '/activity', '/diagnostics', '/commands', '/revisions', '/control-packages', '/source-preview']


class WebRoutesTests(unittest.TestCase):
    def fixture(self):
        app = create_app(hold_connections=True)
        self.addCleanup(app.state.store.close)
        self.addCleanup(app.state.driver.close)
        app.state.driver.factory = Mock(side_effect=AssertionError('No PLC access in web route checks'))
        client = TestClient(app)
        self.addCleanup(client.close)
        return app, client

    def test_all_documents_preserve_bytes_headers_order_and_schema_exclusion(self):
        app, client = self.fixture()
        web = Path(__file__).parents[1] / 'openhmi/web'
        expected = (web / 'index.html').read_bytes()
        routes = [route for route in app.routes if getattr(route, 'path', None) in PAGES]
        self.assertEqual([route.path for route in routes], list(reversed(PAGES)))
        self.assertEqual(app.routes[-1].name, 'static')
        self.assertEqual(app.url_path_for('static', path='index.html'), '/static/index.html')
        for route in routes:
            self.assertEqual(route.name, 'index'); self.assertFalse(route.include_in_schema)
        for path in PAGES:
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content, expected)
                self.assertTrue(response.headers['content-type'].startswith('text/html'))
                self.assertEqual(int(response.headers['content-length']), len(expected))
                self.assertEqual(response.headers['x-openhmi-project'], app.state.project_instance)
                self.assertIn('etag', response.headers); self.assertIn('last-modified', response.headers)
        self.assertTrue(set(PAGES).isdisjoint(app.openapi()['paths']))
        app.state.driver.factory.assert_not_called()

    def test_static_mount_and_unknown_paths_do_not_fall_back_to_shell(self):
        app, client = self.fixture()
        response = client.get('/static/index.html')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, (Path(__file__).parents[1] / 'openhmi/web/index.html').read_bytes())
        self.assertEqual(response.headers['x-openhmi-project'], app.state.project_instance)
        for path in ('/static/missing-asset.js', '/unknown-page', '/api/unknown-endpoint'):
            with self.subTest(path=path):
                self.assertEqual(client.get(path).status_code, 404)
        app.state.driver.factory.assert_not_called()
