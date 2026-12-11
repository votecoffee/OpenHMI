"""Read-only workflow schema, real renderers/callbacks and SQL HTTP binding guard."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from pydantic import ValidationError
from openhmi.project_models import Project, WorkflowControl
from openhmi.projects import WorkflowControl as LegacyWorkflow
from openhmi.screens import expanded_controls, referenced_tags
from openhmi.project_source import export_source, read_source
from openhmi.projects import ProjectStore
from tests import test_source_reconciliation as fixtures
from tests.test_frontend_contract import frontend, palette_defaults

CONTROL = dict(kind='workflow', id='sequence', label='Sequence', tag='Step', orientation='horizontal', steps=[
    dict(id='load', value=0, label='Load'), dict(id='press', value=20, label='Press')])


class WorkflowTests(unittest.TestCase):
    fixture = fixtures.SourceReconciliationTests.fixture

    def test_saved_contract_callbacks_quality_and_udt_references(self):
        self.assertIs(LegacyWorkflow, WorkflowControl)
        control = WorkflowControl.model_validate(CONTROL)
        project = Project(title='Workflow', controls=[control], tags=[dict(name='Step', type='integer', initial=20)],
            languages=[dict(code='zh', name='Chinese', flag='cn', translations={'control.sequence.step.press': '压装步骤'})], default_language='zh')
        good = dict(connected=True, values={'Step': 20})
        lives = [good, dict(connected=True, values={'Step': 99}), dict(connected=True, values={'Step': 0}, samples={'Step': {'quality': 'stale'}}),
                 dict(connected=False, values={'Step': 20}), dict(connected=True, values={'Step': 1.5})]
        result = frontend('workflow', project=project.model_dump(), control=control.model_dump(), lives=lives,
            catalog=dict(tags=[dict(name='Step', type='number', integer=True, unscaled=True)], actions=[], security_groups=[]))
        self.assertEqual([item['id'] for item in result['reordered']], ['press', 'load'])
        self.assertTrue(result['renderer'])
        self.assertEqual(Project.model_validate(result['project']).controls[0], control)
        self.assertIn('压装步骤', result['html'][0])
        self.assertIn('aria-current="step"', result['html'][0])
        self.assertIn('Unknown step code: 99', result['html'][1])
        self.assertTrue(all('aria-current="step"' not in html for html in result['html'][1:]))
        self.assertNotIn('<button', result['html'][0])
        self.assertTrue(all('workflow-steps' in html for html in result['html']))
        udt = Project(title='UDT', tags=[dict(name='Machine', type='struct', initial={'Step': 0}, members={'Step': 'integer'})],
            faceplates=[dict(id='machine', name='Machine', members={'Step': 'integer'}, controls=[{**CONTROL, 'tag': '$.Step'}])],
            controls=[dict(kind='faceplate', id='motor', label='Machine', template='machine', root_tag='Machine')])
        expanded = expanded_controls(udt.model_dump())[0]
        self.assertEqual(expanded['tag'], 'Machine.Step')
        self.assertIn('Machine.Step', referenced_tags(expanded))
        defaults = palette_defaults()
        self.assertEqual(defaults['types']['workflow'], 'Workflow')
        for steps in ([CONTROL['steps'][0]] * 2, [CONTROL['steps'][0]], [{**CONTROL['steps'][0], 'value': 1.5}, CONTROL['steps'][1]]):
            with self.assertRaises(ValidationError): WorkflowControl.model_validate({**CONTROL, 'steps': steps})

    def test_actual_save_binding_validation_and_write_rejection(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        app, client, _, _, _, _ = self.fixture(root)
        before = app.state.store.snapshot()
        project = dict(title='Workflow', controls=[CONTROL], tags=[dict(name='Step', type='integer', initial=20)])
        saved = client.put('/api/project/draft', json=dict(expected_revision=before['draft_revision'], project=project))
        self.assertEqual(saved.status_code, 200, saved.text)
        reopened = ProjectStore(root / 'source.sqlite3')
        try:
            self.assertEqual(reopened.snapshot()['draft']['controls'][0]['steps'], CONTROL['steps'])
        finally:
            reopened.close()
        export_source(root / 'source.sqlite3', root / 'workflow-source')
        self.assertEqual(read_source(root / 'workflow-source').project.controls[0], WorkflowControl.model_validate(CONTROL))
        bad = deepcopy(project); bad['tags'][0]['type'] = 'number'
        state = app.state.store.snapshot()
        rejected = client.put('/api/project/draft', json=dict(expected_revision=state['draft_revision'], project=bad))
        self.assertEqual(rejected.status_code, 422, rejected.text)
        self.assertEqual(app.state.store.snapshot(), state)
        client.post('/api/project/apply', json=dict(expected_revision=state['draft_revision'])).raise_for_status()
        with patch.object(app.state.driver, 'write', side_effect=AssertionError('Workflow cannot write')):
            reply = client.put('/api/controls/sequence/value', json=dict(value=0, expected_revision=app.state.store.snapshot()['active_revision']))
        self.assertEqual(reply.status_code, 404, reply.text)
        self.assertIn('Active edit control not found', reply.text)
