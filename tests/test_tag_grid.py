"""Typed tag dataset, actual settings/rendering and SQL/HTTP rejection boundaries."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from pydantic import ValidationError
from openhmi.project_models import Project, TagGridControl
from openhmi.projects import TagGridControl as LegacyGrid
from openhmi.screens import expanded_controls, referenced_tags
from openhmi.project_source import export_source, read_source
from tests import test_source_reconciliation as fixtures
from tests.test_frontend_contract import frontend

ROWS = [dict(id='value', tag='Value', label='Pressure', value_type='number', decimals=2, unit='bar'),
        dict(id='ready', tag='Ready', label='Ready', value_type='boolean'),
        dict(id='code', tag='Code', label='Code', value_type='string')]
CONTROL = dict(kind='tag_grid', id='grid', label='Live tags', rows=ROWS, page_size=3)
TAGS = [dict(name='Value', type='number', initial=12.5), dict(name='Ready', type='boolean', initial=False), dict(name='Code', type='string', initial='0012')]


class TagGridTests(unittest.TestCase):
    fixture = fixtures.SourceReconciliationTests.fixture

    def test_actual_fields_serializers_types_quality_and_udt_references(self):
        self.assertIs(TagGridControl, LegacyGrid)
        control = TagGridControl.model_validate(CONTROL)
        project = Project(title='Grid', tags=TAGS, controls=[control], languages=[dict(code='zh', name='Chinese', flag='cn',
            translations={'control.grid.row.value.label': '压力'})], default_language='zh')
        live = dict(connected=True, values={'Value': 12.5, 'Ready': False, 'Code': '0012'})
        stale = {**live, 'samples': {'Value': {'quality': 'stale'}}}
        long = {**live, 'values': {**live['values'], 'Code': 'X' * 2001}}
        wrong = {**live, 'values': {**live['values'], 'Code': 12}}
        result = frontend('tag_grid', control=control.model_dump(), project=project.model_dump(), lives=[live, stale, long, wrong],
            catalog=dict(tags=[dict(name=item['name'], type=item['type']) for item in TAGS]))
        self.assertEqual(result['edited'][0]['tag'], 'Ready')
        self.assertEqual(result['edited'][0]['value_type'], 'boolean')
        self.assertEqual(Project.model_validate(result['project']).controls[0], control)
        self.assertIn('12.50', result['html'][0]); self.assertIn('压力', result['html'][0])
        self.assertIn('0012', result['html'][0]); self.assertIn('OFF', result['html'][0])
        self.assertNotIn('12.50', result['html'][1]); self.assertIn('0012', result['html'][1])
        self.assertIn('Text truncated', result['html'][2]); self.assertNotIn('X' * 2001, result['html'][2])
        self.assertIn('12.50', result['html'][3]); self.assertNotIn('0012', result['html'][3])
        self.assertEqual(result['paged'].count('data-row-id='), 1)
        self.assertEqual(result['resolved']['rows'][0]['tag'], 'Machine.Value')
        udt = Project(title='UDT', tags=[dict(name='Machine', type='struct', initial={'Value': 1.0}, members={'Value': 'number'})],
            faceplates=[dict(id='table', name='Table', members={'Value': 'number'}, controls=[{**CONTROL, 'rows': [{**ROWS[0], 'tag': '$.Value'}]}])],
            controls=[dict(kind='faceplate', id='panel', template='table', root_tag='Machine', label='Panel')])
        self.assertIn('Machine.Value', referenced_tags(expanded_controls(udt.model_dump())[0]))
        for patch in [dict(page_size=0), dict(rows=ROWS * 100), dict(rows=[ROWS[0], ROWS[0]]), dict(sql='SELECT *')]:
            with self.assertRaises(ValidationError): TagGridControl.model_validate({**CONTROL, **patch})

    def test_sql_http_binding_source_and_readonly_boundary(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        app, client, _, _, _, _ = self.fixture(root)
        project = dict(title='Grid', controls=[CONTROL], tags=TAGS)
        before = app.state.store.snapshot()
        reply = client.put('/api/project/draft', json=dict(project=project, expected_revision=before['draft_revision']))
        self.assertEqual(reply.status_code, 200, reply.text)
        export_source(root / 'source.sqlite3', root / 'grid-source')
        self.assertEqual(read_source(root / 'grid-source').project.controls[0], TagGridControl.model_validate(CONTROL))
        state = app.state.store.snapshot()
        for changes in ({'value_type': 'boolean'}, {'tag': 'Missing'}):
            bad = deepcopy(project); bad['controls'][0]['rows'][0].update(changes)
            reply = client.put('/api/project/draft', json=dict(project=bad, expected_revision=state['draft_revision']))
            self.assertEqual(reply.status_code, 422, reply.text)
            self.assertEqual(app.state.store.snapshot(), state)
        client.post('/api/project/apply', json=dict(expected_revision=state['draft_revision'])).raise_for_status()
        with patch.object(app.state.driver, 'write', side_effect=AssertionError('Grid cannot write')):
            denied = client.put('/api/controls/grid/value', json=dict(value=0, expected_revision=app.state.store.snapshot()['active_revision']))
        self.assertEqual(denied.status_code, 404, denied.text)
