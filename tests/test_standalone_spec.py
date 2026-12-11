"""Execute the generated spec against fake build primitives to check artifact inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from scripts.windows_standalone_spec import NOTICE_FILES, standalone_spec

SOURCE = '''
a = Analysis(['entry.py'], pathex=['repo'], hiddenimports=['openhmi.script_worker'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='OpenHMI', console=True,
          icon=['app.ico'], bootloader_ignore_signals=False)
coll = COLLECT(exe, a.binaries, a.datas, name='OpenHMI')
'''


class StandaloneSpecTests(unittest.TestCase):
    def test_standalone_keeps_analysis_options_and_bundles_binaries_data_and_notices(self):
        with TemporaryDirectory() as directory:
            for name in NOTICE_FILES:
                (Path(directory) / name).write_text('notice', encoding='utf-8')
            generated = standalone_spec(SOURCE, directory, 'OpenHMI-0.1.0a1-windows-x64')
            calls = []
            analysis = SimpleNamespace(pure=['pure'], scripts=['entry'], binaries=[('dll', 'source', 'BINARY')],
                                       datas=[('font', 'source', 'DATA')])
            def construct(*args, **kwargs):
                calls.append((args, kwargs))
                return analysis
            def exe(*args, **kwargs):
                calls.append((args, kwargs))
            def collect(*args, **kwargs):
                self.fail('Standalone spec must not collect a companion folder')
            exec(compile(generated, 'generated.spec', 'exec'),
                 dict(Analysis=construct, PYZ=lambda value: 'pyz', EXE=exe, COLLECT=collect))
            self.assertEqual(calls[0][1]['hiddenimports'], ['openhmi.script_worker'])
            self.assertEqual(calls[1][0][2], analysis.binaries)
            self.assertEqual(calls[1][0][3], analysis.datas)
            self.assertEqual({row[0] for row in analysis.datas}, {'font', *('notices/' + name for name in NOTICE_FILES)})
            self.assertFalse(calls[1][1]['exclude_binaries'])
            self.assertTrue(calls[1][1]['console'])
            self.assertEqual(calls[1][1]['icon'], ['app.ico'])
            self.assertEqual(calls[1][1]['name'], 'OpenHMI-0.1.0a1-windows-x64')

    def test_missing_notices_unknown_layout_or_escaping_name_refuse_generation(self):
        with TemporaryDirectory() as directory:
            for source, name in [(SOURCE, 'OpenHMI'), (SOURCE.replace('Analysis(', 'Other('), 'OpenHMI'),
                                  (SOURCE, '../OpenHMI')]:
                with self.assertRaises(ValueError):
                    standalone_spec(source, directory, name)
