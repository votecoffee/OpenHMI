"""Stateless recipe panels preserve typed content and workspace-owned draft callbacks."""
import unittest

from openhmi.recipe_models import RecipeContent, RecipePolicy
from tests.test_frontend_contract import frontend


class RecipeAuthoringContractTests(unittest.TestCase):
    def test_content_policy_callbacks_disabled_state_and_bundle_boundaries(self):
        content = RecipeContent.model_validate(dict(title='Recipe 设备', description='Draft', image_id='a' * 64, parameters=[
            dict(name='count', label='Count', type='integer', value=0),
            dict(name='ready', label='Ready', type='boolean', value=False),
            dict(name='serial', label='Serial', type='text', value='001设备')]))
        policy = RecipePolicy(editing_permit_tag='Permit', approval_enabled=False)
        result = frontend('recipe_authoring', content=content.model_dump(), policy=policy.model_dump(), catalog={'tags': [
            {'name': 'Permit', 'type': 'boolean'}, {'name': 'Numeric', 'type': 'number'}]})
        self.assertTrue(result['unchanged'])
        self.assertEqual(result['code'], ['R002']); self.assertEqual(result['dirty'], [True])
        self.assertEqual(RecipeContent.model_validate(result['edits'][0]), content.model_copy(update={'title': 'Updated 设备'}))
        self.assertEqual(RecipeContent.model_validate(result['edits'][1]), content.model_copy(update={'image_id': None}))
        self.assertFalse(RecipePolicy.model_validate(result['policies'][0]).editing_enabled)
        self.assertIsNone(RecipePolicy.model_validate(result['policies'][1]).editing_permit_tag)
        self.assertIn('001设备', result['content']); self.assertIn('Recipe 设备', result['content'])
        self.assertGreaterEqual(result['locked'].count('<fieldset disabled=""'), 2)
        self.assertNotIn('Numeric', result['policy']); self.assertIn('Permit', result['policy'])
        self.assertEqual(result['blocked'].count('<button disabled=""'), 3)
        for paths in result['dependencies'].values():
            for name in ('recipes.jsx', 'recipe-transfers.jsx', 'recipe-library.mjs'):
                self.assertFalse(any(path.endswith('/' + name) for path in paths), name)
        for name in ('recipe-api.mjs', 'api.mjs', 'runtime-api.mjs'):
            self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies']['content']), name)
