"""Actual palette choice/UTC callbacks and serializers against strict Python models."""
import unittest
from pydantic import TypeAdapter, ValidationError

from openhmi.project_models import Control
from tests.test_frontend_contract import frontend


CATALOG = dict(tags=[dict(name='Count', type='number', integer=True, writable=True, unscaled=True),
                     dict(name='Text', type='string', writable=True)],
               actions=[], security_groups=[], faceplates=[], commands=[], screens=[], connections=[])
CONTROL = TypeAdapter(Control)


class InputFieldsContractTests(unittest.TestCase):
    def test_text_choices_preserve_empty_numeric_looking_and_unicode_values(self):
        result = frontend('input_fields', catalog=CATALOG, tag='Text', options=[
            dict(value='001', label='Code'), dict(value='', label='Empty')], actions=[
                dict(field='Choice label', value='设备'), dict(field='Tag value', value='001设备'),
                dict(button='Add choice'), dict(button='Remove choice', row=2)])
        self.assertTrue(result['compatible']); self.assertTrue(result['palette']); self.assertTrue(result['inputUnchanged'])
        for state in result['states']: CONTROL.validate_python(state['control'])
        self.assertEqual(result['states'][0]['control']['options'][0]['value'], '001')
        options = result['states'][-1]['control']['options']
        self.assertEqual(options, [dict(value='001设备', label='设备'), dict(value='', label='Empty')])
        self.assertTrue(all(button['disabled'] for button in result['states'][0]['buttons'] if button['label'] == 'Remove choice'))
        for name in ('discrete-input.jsx', 'edit-control.jsx', 'runtime-api.mjs', 'security.jsx', 'controls.jsx', 'api.mjs'):
            self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies']), name)

    def test_numeric_conversion_invalid_edit_and_choice_capacity(self):
        result = frontend('input_fields', catalog=CATALOG, component='RadioGroup', tag='Count', options=[
            dict(value=0, label='Zero'), dict(value=2, label='Two')], actions=[
                dict(button='Add choice'), dict(field='Value type', value='string'),
                dict(field='Value type', value='integer'), dict(field='Tag value', row=1, value='1.5'),
                dict(field='Tag value', row=1, value='4'), dict(button='Remove choice', row=2)])
        self.assertTrue(result['palette']); self.assertTrue(result['inputUnchanged'])
        for index, state in enumerate(result['states']):
            if index == 4:
                with self.assertRaises(ValidationError): CONTROL.validate_python(state['control'])
            else: CONTROL.validate_python(state['control'])
        self.assertEqual([item['value'] for item in result['states'][1]['control']['options']], [0, 2, 1])
        self.assertEqual([item['value'] for item in result['states'][2]['control']['options']], ['0', '2', '1'])
        self.assertEqual([item['value'] for item in result['states'][-1]['control']['options']], [0, 4])
        full = frontend('input_fields', catalog=CATALOG, tag='Count', options=[dict(value=index, label=str(index)) for index in range(32)])
        CONTROL.validate_python(full['states'][0]['control'])
        self.assertTrue(next(button['disabled'] for button in full['states'][0]['buttons'] if button['label'] == 'Add choice'))

    def test_utc_limit_palette_callback_and_boundary_markup(self):
        result = frontend('input_fields', catalog=CATALOG, mode='date', value=0, values=[
            '1970-01-01T00:00:00', '9999-12-31T23:59:59', '', 'not-a-date'])
        self.assertTrue(result['compatible']); self.assertTrue(result['palette'])
        self.assertEqual(result['canonical'], result['legacy'])
        self.assertEqual(result['changes'], [0, 253402300799, None, None])
        self.assertIn('min="1970-01-01T00:00:00"', result['canonical'])
        self.assertIn('max="9999-12-31T23:59:59"', result['canonical'])
