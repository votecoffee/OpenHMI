"""Opt-in trusted fixture code for inspecting actual frozen Python cleanup."""
import ast
import hashlib
from pathlib import Path


def append_transport_checks(worker, legacy, report_path):
    source = Path(__file__).with_name('inspect-python-transport.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    functions = {'cleanup_case', 'inspect_transport'}
    nodes = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
             or isinstance(node, ast.FunctionDef) and node.name in functions]
    if {node.name for node in nodes if isinstance(node, ast.FunctionDef)} != functions:
        raise ValueError('Transport diagnostic source layout changed')
    diagnostic = ast.unparse(ast.Module(body=nodes, type_ignores=[]))
    identity = hashlib.sha256(source.encode('utf-8')).hexdigest()
    common = diagnostic + f'''
def _frozen_transport_report():
    report = inspect_transport()
    report['frozen'] = bool(getattr(sys, 'frozen', False))
    report['probe_source_sha256'] = {identity!r}
    return report
'''
    with Path(worker).open('a', encoding='utf-8') as output:
        output.write('\n' + common + '''
_transport_original_probe = probe
def probe(payload, context):
    result = _transport_original_probe(payload, context)
    result['transport_cleanup'] = _frozen_transport_report()
    return result
''')
    with Path(legacy).open('a', encoding='utf-8') as output:
        output.write('\n' + common + f'''
_transport_original_register = register
def register(app):
    _transport_original_register(app)
    Path({str(report_path)!r}).write_text(json.dumps(_frozen_transport_report(), indent=2) + '\\n', encoding='utf-8')
''')
    return identity


def verify_transport_report(report, expected_python, expected_source):
    assert report['frozen'] is True and report['ok'] is True, report
    assert report['python'].split()[0] == expected_python, report
    assert report['probe_source_sha256'] == expected_source, report
    assert [item['synthetic_shutdown_reset'] for item in report['cases']] == [False, True]
    assert all(item['error'] is None and item['socket_cleared'] and item['server_detached'] and item['marked_lost']
               for item in report['cases']), report
