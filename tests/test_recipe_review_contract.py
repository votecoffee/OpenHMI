"""Actual recipe callbacks and SQL audit rendering preserve workspace gates."""
from html import unescape
from itertools import product
import unittest

from openhmi.recipe_models import RecipeContent
from tests.test_frontend_contract import frontend
from tests.test_recipe_mutation_contract import recipe_route_fixture


class RecipeReviewContractTests(unittest.TestCase):
    def test_sql_revisions_role_gate_matrix_and_audit_rendering(self):
        client, _, _, driver = recipe_route_fixture(self)
        content = RecipeContent(title='设备 001', parameters=[
            dict(name='count', label='Count', type='integer', value=0),
            dict(name='ready', label='Ready', type='boolean', value=False),
            dict(name='serial', label='Serial', type='text', value='001设备')]).model_dump()
        def post(path, **body):
            response = client.post(path, json={**body, 'reason': 'Offline review 设备'})
            self.assertEqual(response.status_code, 200, response.text)
            return response.json()
        revision = post('/api/recipes', code='REVIEW', content=content)
        revisions = [revision]
        for action in ('submit', 'approve', 'withdraw'):
            revision = post(f"/api/recipe-revisions/{revision['id']}/transition",
                            action=action, expected_version=revision['version'])
            revisions.append(revision)
        for number in (2, 3):
            revision = post(f"/api/recipes/{revision['recipe_id']}/revisions",
                            expected_latest_revision=revision['id'], parent_revision=revision['id'],
                            content={**content, 'title': f'Updated 设备 {number}', 'parameters': [
                                {**item, 'value': number if item['name'] == 'count' else item['value']}
                                for item in content['parameters']]})
            revisions.append(revision)
        for action in ('submit', 'reject'):
            revision = post(f"/api/recipe-revisions/{revision['id']}/transition",
                            action=action, expected_version=revision['version'])
            revisions.append(revision)
        library = client.get('/api/recipes').json()
        sources = {item['status']: item for item in revisions + library['revisions']}
        self.assertEqual(set(sources), {'draft', 'in_review', 'approved', 'withdrawn', 'rejected', 'superseded'})
        cases, expected = [], []
        for source, roles, flags in product([None, *sources.values()],
                [[], ['operator'], ['engineer'], ['approver'], ['administrator']], product([False, True], repeat=6)):
            editable, busy, blocked, dirty, editing, approval = flags
            cases.append(dict(source=source, roles=roles, editable=editable, busy=busy, blocked=blocked,
                              dirty=dirty, state={'gates': {'editing': {'allowed': editing}, 'approval': {'allowed': approval}}}))
            actions = [('Save new revision' if source else 'Create recipe', 'save', editable and not busy)]
            status = source['status'] if source else None
            engineer = bool(set(roles) & {'engineer', 'administrator'})
            approver = bool(set(roles) & {'approver', 'administrator'})
            if status == 'draft': actions += [('Submit for approval', 'submit', engineer and not blocked and not dirty and editing)]
            if status == 'in_review': actions += [(text, action, approver and not blocked and approval)
                for text, action in [('Approve for production', 'approve'), ('Reject revision', 'reject')]]
            if status == 'approved': actions += [('Withdraw approval', 'withdraw', approver and not blocked and not dirty and approval)]
            expected.append({'buttons': [{'text': text, 'disabled': not enabled} for text, _, enabled in actions],
                             'calls': [action for _, action, enabled in actions if enabled]})
        result = frontend('recipe_review', cases=cases, audit=library['audit'])
        self.assertEqual(result['cases'], expected); self.assertTrue(result['unchanged'])
        for text in ('Fixture Engineer Δ', 'Offline review 设备', 'Updated 设备', 'parameters', 'null', 'false', '001设备'):
            self.assertIn(text, result['history'])
        self.assertIn('parameters.count.value</strong>: null → 0', unescape(result['history']))
        self.assertIn('parameters.ready.value</strong>: null → false', unescape(result['history']))
        self.assertIn('<tbody></tbody>', result['empty']); self.assertEqual(len(cases), 2240)
        for name in ('recipes.jsx', 'recipe-api.mjs', 'api.mjs', 'recipe-transfers.jsx'):
            self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies']), name)
        driver.read.assert_not_called(); driver.load_recipe.assert_not_called()
