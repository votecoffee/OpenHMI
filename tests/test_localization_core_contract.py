"""Legacy and canonical localization consumers share one context and pure catalog."""
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend


class LocalizationCoreContractTests(unittest.TestCase):
    def test_shared_context_exports_interpolation_fallbacks_and_saved_languages(self):
        project = Project.model_validate(dict(title='Languages', controls=[], default_language='ar', languages=[
            dict(code='en', name='English', flag='us', direction='ltr', translations={'probe.label': ''}),
            dict(code='ar', name='العربية', flag='sa', direction='rtl',
                 translations={'probe.label': '设备 {count} {enabled} {unknown}', 'ui.on': 'تشغيل'}),
        ]))
        english = {**project.model_dump(), 'default_language': 'en'}
        result = frontend('localization_core', project=project.model_dump(), cases=[project.model_dump(), english, {}],
                          alarm={'message': 'Alarm source', 'messages': {'ar': 'إنذار'}})
        self.assertTrue(result['compatible'])
        self.assertEqual(Project.model_validate(result['project']), project)
        self.assertEqual(result['canonical'], result['legacy'])
        for item in result['canonical']:
            self.assertTrue(item['snapshot']['sharedContext']); self.assertTrue(item['snapshot']['sharedUi'])
        arabic, en, empty = [item['snapshot'] for item in result['canonical']]
        self.assertEqual((arabic['language'], arabic['direction'], arabic['ui'], arabic['alarm']), ('ar', 'rtl', 'تشغيل', 'إنذار'))
        self.assertEqual(arabic['text'], '设备 0 false {unknown}')
        self.assertEqual(en['text'], 'Fallback 0 false {unknown}')
        self.assertEqual(en['alarm'], 'Alarm source')
        self.assertEqual(empty['language'], 'en'); self.assertEqual(empty['ui'], 'ON')
        self.assertEqual(result['fallback'], {'same': True, 'text': 'ON'})
        self.assertIn('/sa.svg', result['canonical'][0]['html'])
        self.assertIn('disabled=""', result['canonical'][2]['html'])
        for owner in ('core', 'readout'):
            for name in ('localization.jsx', 'language-selector.jsx', 'api.mjs', 'runtime-api.mjs', 'security.jsx'):
                self.assertFalse(any(path.endswith('/' + name) for path in result['dependencies'][owner]), (owner, name))
        self.assertFalse(any(path.endswith('/localization.jsx') for path in result['dependencies']['selector']))
