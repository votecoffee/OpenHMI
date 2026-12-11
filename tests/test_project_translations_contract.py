"""Production translation enumeration against all saved palette control families."""
import copy
import unittest

from openhmi.project_models import Project
from tests.test_frontend_contract import frontend, palette_defaults


class ProjectTranslationsContractTests(unittest.TestCase):
    def test_palette_screen_tab_alarm_and_ui_keys_preserve_saved_translation_data(self):
        project = Project.model_validate(palette_defaults()['project']).model_dump()
        project['title'] = '设备 overview'
        for control in project['controls']: control['label'] = control['kind'] + ' 设备'
        layout = dict(width=640, height=480,
            boxes={control['id']: dict(x=0, y=0, width=64, height=32) for control in project['controls']},
            containers={'TranslationTabs': dict(x=0, y=0, width=320, height=240, mode='tabs', members=[],
                panels=[dict(id='status', label='状态'), dict(id='details', label='Details')])})
        project['layout'] = layout
        project['screens'] = [dict(id='detail', title='详细', controls=copy.deepcopy(project['controls']), layout=copy.deepcopy(layout))]
        project['alarms'] = [dict(id='fault', tag='ProcessAlarm', message='Alarm 设备', cause='', response='1. Inspect.\n2. Reset.')]
        project = Project.model_validate(project)
        result = frontend('project_translations', project=project.model_dump())
        self.assertTrue(result['compatible']); self.assertTrue(result['unchanged'])
        self.assertEqual(Project.model_validate(result['project']), project)
        entries = dict(result['entries'])
        self.assertEqual(len(entries), len(result['entries']))
        self.assertEqual(result['entries'][0], ['screen.title', '设备 overview'])
        self.assertEqual(entries['screen.detail.title'], '详细')
        self.assertEqual(entries['control.TranslationTabs.panel.status'], '状态')
        self.assertEqual(entries['control.detail__TranslationTabs.panel.details'], 'Details')
        self.assertEqual(entries['alarm.fault.cause'], '')
        self.assertEqual(entries['alarm.fault.response'], '1. Inspect.\n2. Reset.')
        self.assertEqual({key.removeprefix('ui.') for key in entries if key.startswith('ui.')}, set(result['uiKeys']))
        for control in project.controls:
            self.assertEqual(entries['control.' + control.id + '.label'], control.label)
            self.assertEqual(entries['control.detail__' + control.id + '.label'], control.label)
        by_kind = {control.kind: control for control in project.controls}
        examples = [('dropdown', 'choice.0'), ('multi_state', 'state.0'), ('workflow', 'step.prepare'),
                    ('bitfield', 'bit.0'), ('stack_light', 'lamp.0'), ('permissives', 'check.0'),
                    ('tag_grid', 'column.name'), ('tag_grid', 'row.' + by_kind['tag_grid'].rows[0].id + '.label'), ('image', 'alt_text'),
                    ('radar', 'series.0.unit'), ('xy', 'x_unit')]
        for kind, suffix in examples:
            key = 'control.' + by_kind[kind].id + '.' + suffix
            self.assertTrue(key in entries, key)
        translated = project.model_dump()
        translated['languages'][0]['translations'] = {key: '译 ' + source for key, source in entries.items()}
        translated = Project.model_validate(translated)
        replay = frontend('project_translations', project=translated.model_dump())
        self.assertEqual(Project.model_validate(replay['project']), translated)
        self.assertEqual(replay['entries'], result['entries'])
        for paths in result['dependencies'].values():
            for name in ('localization.jsx', 'project-settings.jsx', 'api.mjs', 'runtime-api.mjs', 'security.jsx'):
                self.assertFalse(any(path.endswith('/' + name) for path in paths), name)
            self.assertFalse(any('node_modules/react' in path for path in paths))
        self.assertEqual(result['dependencies']['catalog'], ['frontend/ui-text.mjs'])

    def test_empty_project_still_lists_title_and_all_ui_text_without_mutation(self):
        result = frontend('project_translations', project=Project(title='Empty', controls=[]).model_dump())
        self.assertTrue(result['unchanged']); self.assertTrue(result['compatible'])
        self.assertEqual(len(result['entries']), 1 + len(result['uiKeys']))
