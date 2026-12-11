"""Typed tag dataset, actual settings/rendering and SQL/HTTP rejection boundaries."""
from copy import deepcopy
import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from pydantic import ValidationError
from openhmi.project_models import Project, TagGridControl, TagGridColumn
from openhmi.project_source import ProjectSource
from openhmi.project_diff import digest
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

    def test_all_row_quality_counts_duplicates_and_unavailable_types(self):
        configured = TagGridControl.model_validate({**CONTROL, 'rows': [*ROWS, {**ROWS[0], 'id': 'duplicate'}]})
        project = Project(title='Quality', controls=[configured], tags=TAGS)
        live = dict(connected=True, values={'Value': 0, 'Ready': False, 'Code': ''},
            samples={name: dict(quality='good') for name in ('Value', 'Ready', 'Code')})
        stale = deepcopy(live); stale['samples']['Value']['quality'] = 'stale'
        wrong = deepcopy(live); wrong['values']['Code'] = 17
        missing = deepcopy(live); del missing['values']['Code']; del missing['samples']['Code']
        pending = deepcopy(live); pending['samples']['Ready']['quality'] = 'pending'
        result = frontend('tag_grid', control=configured.model_dump(), project=project.model_dump(),
            lives=[live, stale, wrong, missing, pending, {**live, 'connected': False}],
            catalog=dict(tags=[dict(name=item['name'], type=item['type']) for item in TAGS]))
        self.assertEqual(result['problems'], [[], [{'id': 'value', 'problem': 'tagStale'}, {'id': 'duplicate', 'problem': 'tagStale'}],
            [{'id': 'code', 'problem': 'badData'}], [{'id': 'code', 'problem': 'badData'}],
            [{'id': 'ready', 'problem': 'tagWaiting'}], [{'id': row.id, 'problem': 'commLoss'} for row in configured.rows]])
        self.assertNotIn('tag-grid-quality', result['html'][0])
        self.assertIn('2 of 4 rows unavailable', result['html'][1])
        self.assertIn('1 of 4 rows unavailable', result['html'][2])
        self.assertEqual(Project.model_validate(result['project']).controls[0], configured)

    def test_export_contract_quality_formatting_escaping_and_defaults(self):
        legacy = TagGridControl.model_validate(CONTROL)
        self.assertNotIn('export_enabled', legacy.model_dump())
        self.assertEqual(legacy.model_dump(), TagGridControl.model_validate({**CONTROL, 'export_enabled': False}).model_dump())
        configured = TagGridControl.model_validate({**CONTROL, 'export_enabled': True})
        project = Project(title='CSV', controls=[configured], tags=TAGS)
        live = dict(connected=True, values={'Value': 0, 'Ready': False, 'Code': '0012'},
            samples={name: dict(quality='good', timestamp='2026-12-11T14:00:00-05:00') for name in ('Value', 'Ready', 'Code')})
        stale = deepcopy(live); stale['samples']['Value']['quality'] = 'stale'
        long = deepcopy(live); long['values']['Code'] = '文' * 2001
        formula = deepcopy(live); formula['values']['Code'] = '\t=1+1'
        quoted = deepcopy(live); quoted['values']['Code'] = '设备,"quoted"\nline'
        empty = deepcopy(live); empty['values']['Code'] = ''
        result = frontend('tag_grid', control=configured.model_dump(), project=project.model_dump(),
            lives=[live, stale, long, formula, quoted, {**live, 'connected': False}, empty],
            labels={'value': '=unsafe'}, catalog=dict(tags=[dict(name=item['name'], type=item['type']) for item in TAGS]))
        tables = [list(csv.reader(StringIO(raw.lstrip('\ufeff')))) for raw in result['csv']]
        self.assertEqual(tables[0][1][:3], ["'=unsafe", '0.00 bar', 'Good'])
        self.assertEqual(tables[0][2][1], 'OFF'); self.assertEqual(tables[0][3][1], '0012')
        self.assertEqual(tables[0][1][-3:], ['2026-12-11T19:00:00.000Z', '2026-12-11T20:00:00.000Z', 'false'])
        self.assertEqual(tables[1][1][1:3], ['', 'tagStale'])
        self.assertEqual(tables[2][3][1], '文' * 2000 + '…'); self.assertEqual(tables[2][3][-1], 'true')
        self.assertEqual(tables[3][3][1], "'\t=1+1")
        self.assertEqual(tables[4][3][1], '设备,"quoted"\nline')
        self.assertTrue(all(row[1] == '' and row[2] == 'commLoss' for row in tables[5][1:]))
        self.assertEqual(tables[6][3][1:3], ['', 'Good'])
        self.assertIs(result['exportEdited'], True)
        self.assertTrue(result['fieldsCompatible'])
        self.assertEqual(Project.model_validate(result['project']).controls[0], configured)
        self.assertTrue(result['resolved']['export_enabled'])
        self.assertEqual(referenced_tags(configured.model_dump()), referenced_tags(legacy.model_dump()))
        for bad in ('true', 1, None):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                TagGridControl.model_validate({**CONTROL, 'export_enabled': bad})

    def test_sort_contract_static_translated_names_stable_ties_and_defaults(self):
        legacy = TagGridControl.model_validate(CONTROL)
        self.assertNotIn('sort_enabled', legacy.model_dump())
        self.assertEqual(legacy.model_dump(), TagGridControl.model_validate({**CONTROL, 'sort_enabled': False}).model_dump())
        configured = TagGridControl.model_validate({**CONTROL, 'sort_enabled': True,
            'rows': [*ROWS, {**ROWS[0], 'id': 'duplicate'}]})
        project = Project(title='Sorting', controls=[configured], tags=TAGS)
        result = frontend('tag_grid', control=configured.model_dump(), project=project.model_dump(),
            lives=[dict(connected=True, values={'Value': 12.5, 'Ready': False, 'Code': '0012'})],
            catalog=dict(tags=[dict(name=item['name'], type=item['type']) for item in TAGS]),
            labels={'value': '设备10', 'ready': '设备2', 'code': '设备1', 'duplicate': '设备10'}, language='zh',
            sorts=[dict(key='name', direction=direction) for direction in ('ascending', 'descending', '')]
                + [dict(key='tag', direction='ascending'), dict(key='value', direction='ascending'),
                   dict(key='name', direction='ascending', language='en-12')])
        self.assertEqual(result['sorted'], [['code', 'ready', 'value', 'duplicate'], ['value', 'duplicate', 'ready', 'code'],
            ['value', 'ready', 'code', 'duplicate'], ['code', 'ready', 'value', 'duplicate'], ['value', 'ready', 'code', 'duplicate'],
            ['code', 'ready', 'value', 'duplicate']])
        self.assertIs(result['sortEdited'], True)
        self.assertEqual(Project.model_validate(result['project']).controls[0], configured)
        self.assertTrue(result['resolved']['sort_enabled'])
        self.assertIn('aria-sort="none"', result['html'][0])
        self.assertEqual(referenced_tags(configured.model_dump()), referenced_tags(legacy.model_dump()))
        for bad in ('true', 1, None):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                TagGridControl.model_validate({**CONTROL, 'sort_enabled': bad})

    def test_search_contract_unicode_and_legacy_hash(self):
        legacy = TagGridControl.model_validate(CONTROL)
        self.assertNotIn('search_enabled', legacy.model_dump())
        self.assertEqual(legacy.model_dump(), TagGridControl.model_validate({**CONTROL, 'search_enabled': False}).model_dump())
        configured = TagGridControl.model_validate({**CONTROL, 'search_enabled': True})
        project = Project(title='Search', controls=[configured], tags=TAGS)
        result = frontend('tag_grid', control=configured.model_dump(), project=project.model_dump(),
            lives=[dict(connected=True, values={'Value': 12.5, 'Ready': False, 'Code': '0012'})],
            catalog=dict(tags=[dict(name=item['name'], type=item['type']) for item in TAGS]),
            searches=['pressure', '压力', 'ＶＡＬＵＥ', '  rEaDy  ', '12.5', 'missing', '   '], labels={'value': '压力'})
        self.assertEqual(result['filtered'], [['value'], ['value'], ['value'], ['ready'], [], [], ['value', 'ready', 'code']])
        self.assertIs(result['searchEdited'], True)
        self.assertEqual(Project.model_validate(result['project']).controls[0], configured)
        self.assertIn('Search rows', result['html'][0])
        self.assertTrue(result['resolved']['search_enabled'])
        self.assertEqual(referenced_tags(configured.model_dump()), referenced_tags(legacy.model_dump()))
        for bad in ('true', 1, None):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                TagGridControl.model_validate({**CONTROL, 'search_enabled': bad})

    def test_column_contract_callbacks_fallback_and_legacy_hash(self):
        control = TagGridControl.model_validate(CONTROL)
        self.assertNotIn('columns', control.model_dump())
        project = Project(title='Old grid', tags=TAGS, controls=[control])
        old = project.model_dump()
        source = ProjectSource(format='openhmi.source', version=2, project_id='a' * 32, base_revision=1,
            base_hash=digest(old), base_project=Project.model_validate(old), project=project)
        self.assertEqual(source.base_hash, digest(source.base_project.model_dump()))
        actual = frontend('tag_grid', control=control.model_dump(), project=old, lives=[dict(connected=True, values={'Value': 12.5, 'Ready': False, 'Code': '0012'})],
            catalog=dict(tags=[dict(name=item['name'], type=item['type']) for item in TAGS]), editColumns=True,
            columnCases=[[], [dict(key='sql', label='Query')]])
        self.assertEqual([column['key'] for column in actual['columns']], ['value', 'name', 'quality', 'tag'])
        for normalized in actual['normalizedColumns']:
            self.assertEqual([column['key'] for column in normalized], ['name', 'value', 'quality'])
        configured = TagGridControl.model_validate({**CONTROL, 'columns': actual['columns']})
        self.assertEqual(configured.columns[-1], TagGridColumn(key='tag', label='Tag'))
        for columns in ([dict(key='name', label='Name')] * 3, [dict(key=key, label=key) for key in ['name', 'value', 'tag']]):
            with self.assertRaises(ValidationError): TagGridControl.model_validate({**CONTROL, 'columns': columns})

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
        configured = {**CONTROL, 'search_enabled': True, 'sort_enabled': True, 'export_enabled': True, 'columns': [dict(key=key, label=label) for key, label in
            [('value', 'Reading'), ('name', 'Name'), ('quality', '状态'), ('unit', 'Units'), ('tag', 'Tag')]]}
        project = dict(title='Grid', controls=[configured], tags=TAGS)
        before = app.state.store.snapshot()
        reply = client.put('/api/project/draft', json=dict(project=project, expected_revision=before['draft_revision']))
        self.assertEqual(reply.status_code, 200, reply.text)
        export_source(root / 'source.sqlite3', root / 'grid-source')
        self.assertEqual(read_source(root / 'grid-source').project.controls[0], TagGridControl.model_validate(configured))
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
