"""Derive a standalone EXE from the pinned builder's reviewed Analysis/PYZ."""

import ast
import copy
from pathlib import Path
import re

NOTICE_FILES = ('LICENSE.txt', 'READ-ME.md', 'package-management.md', 'BUILD-DEPENDENCIES.lock',
                'PYTHON-DEPENDENCY-NOTICES.txt', 'PYTHON-LICENSE.txt', 'FONT-LICENSE.txt',
                'FLAG-LICENSE.txt', 'BROWSER-DEPENDENCY-NOTICES.txt')


def standalone_spec(source, bundle, name):
    if not re.fullmatch(r'[A-Za-z0-9_+.-]{1,100}', name) or name in ('.', '..'):
        raise ValueError('Invalid standalone executable name')
    tree = ast.parse(source)
    assignments = {node.targets[0].id: node for node in tree.body
                   if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
    for variable, constructor in [('a', 'Analysis'), ('pyz', 'PYZ'), ('exe', 'EXE'), ('coll', 'COLLECT')]:
        node = assignments.get(variable)
        if not node or not isinstance(node.value, ast.Call) or not isinstance(node.value.func, ast.Name) or node.value.func.id != constructor:
            raise ValueError('Unsupported generated PyInstaller spec layout')
    original = assignments['exe']
    exe = copy.deepcopy(original)
    keys = {keyword.arg: keyword for keyword in exe.value.keywords}
    if 'exclude_binaries' not in keys or 'name' not in keys or len(exe.value.args) < 2:
        raise ValueError('Generated executable options are missing')
    keys['exclude_binaries'].value = ast.Constant(False)
    keys['name'].value = ast.Constant(name)
    exe.value.args[2:2] = [ast.Attribute(ast.Name('a', ast.Load()), 'binaries', ast.Load()),
                           ast.Attribute(ast.Name('a', ast.Load()), 'datas', ast.Load())]
    notices = []
    for filename in NOTICE_FILES:
        path = Path(bundle).resolve() / filename
        if not path.is_file():
            raise ValueError('Missing standalone notice: ' + filename)
        notices.append(('notices/' + filename, str(path), 'DATA'))
    augment = ast.parse(f'a.datas += {notices!r}').body[0]
    tree.body = tree.body[:tree.body.index(original)] + [augment, exe]
    return '# Generated standalone variant; preserves the original Analysis/PYZ and EXE options.\n' + ast.unparse(ast.fix_missing_locations(tree)) + '\n'
