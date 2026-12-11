"""Tab partition, legacy hashes, localized fragments and actual initial renderer."""
from copy import deepcopy
import unittest
from pydantic import ValidationError
from openhmi.canvas_models import CanvasLayout
from openhmi.project_models import Project
from openhmi.project_source import ProjectSource
from openhmi.project_diff import digest
from openhmi.screens import expanded_controls, referenced_tags
from tests.test_frontend_contract import frontend
from tests import test_control_packages as fixtures

LAYOUT = dict(width=640, height=480, boxes={
    'number': dict(x=10, y=10, width=200, height=100), 'text': dict(x=10, y=120, width=200, height=100)},
    containers={'tabs': dict(x=10, y=10, width=400, height=350, mode='tabs', members=['number', 'text'], panels=[
        dict(id='first', label='Numeric', members=['number']), dict(id='second', label='Text', members=['text'])])})
PROJECT = dict(title='Tabs', controls=[dict(kind='numeric', id='number', label='Value', tag='Value'),
    dict(kind='text', id='text', label='Code', tag='Code')], tags=[dict(name='Value', type='number', initial=1.5), dict(name='Code', type='string', initial='0012')],
    layout=LAYOUT, languages=[dict(code='zh', name='Chinese', flag='cn', translations={'control.tabs.panel.second': '第二组'})], default_language='zh')


class CanvasTabsTests(unittest.TestCase):
    app = fixtures.ControlPackageTests.app
    save = fixtures.ControlPackageTests.save
    export = fixtures.ControlPackageTests.export
    request = fixtures.ControlPackageTests.request

    def test_partition_legacy_hash_renderer_scope_and_demand(self):
        project = Project.model_validate(PROJECT)
        data = project.model_dump()
        data['screens'] = [dict(id='details', title='Details', controls=data['controls'], layout=data['layout'])]
        rendered = frontend('canvas_tabs', project=data, container=data['layout']['containers']['tabs'])
        self.assertEqual(rendered['mounted'], ['number'])
        self.assertIn('第二组', rendered['html'])
        self.assertIn('aria-selected="true"', rendered['html'])
        self.assertEqual(rendered['scoped']['layout']['containers']['tabs']['panels'][0]['members'], ['details__number'])
        self.assertEqual(set().union(*(referenced_tags(control) for control in expanded_controls(project.model_dump()))), {'Value', 'Code'})
        for changes in (dict(panels=[]), dict(panels=[LAYOUT['containers']['tabs']['panels'][0]] * 2), dict(members=['number'])):
            bad = deepcopy(LAYOUT); bad['containers']['tabs'].update(changes)
            with self.assertRaises(ValidationError): CanvasLayout.model_validate(bad)
        legacy = deepcopy(PROJECT); legacy['layout']['containers']['tabs'].update(mode='grid'); legacy['layout']['containers']['tabs'].pop('panels')
        old = Project.model_validate(legacy).model_dump()
        self.assertNotIn('panels', old['layout']['containers']['tabs'])
        source = ProjectSource(format='openhmi.source', version=2, project_id='a' * 32, base_revision=1,
            base_hash=digest(old), project=Project.model_validate(old), base_project=Project.model_validate(old))
        self.assertEqual(source.base_hash, digest(source.base_project.model_dump()))

    def test_http_package_remaps_panel_members_and_translations_atomically(self):
        app, client = self.app()
        self.save(client, PROJECT)
        package = self.export(client, ['tabs'])
        self.assertEqual(package['languages'][0]['translations']['control.tabs.panel.second'], '第二组')
        before = app.state.store.snapshot()
        reply = client.post('/api/control-packages/import', json=self.request(client, package))
        self.assertEqual(reply.status_code, 200, reply.text)
        after = app.state.store.snapshot()
        key, copied = next((key, value) for key, value in after['draft']['layout']['containers'].items() if key != 'tabs')
        self.assertEqual(set(copied['members']), {member for panel in copied['panels'] for member in panel['members']})
        self.assertTrue(set(copied['members']).isdisjoint({'number', 'text'}))
        self.assertEqual(after['draft']['languages'][0]['translations'][f'control.{key}.panel.second'], '第二组')
        self.assertEqual(after['active'], before['active'])
