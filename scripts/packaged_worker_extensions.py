"""PLC-free fixture and assertions for frozen worker snapshot/command support."""

CAPABILITIES = {'python-worker-snapshots-v1', 'python-worker-commands-v1'}


def add_project_fixture(data):
    data['tags'].extend([
        dict(name='WorkerInputs', type='struct', initial={'Enabled': False, 'Count': 0, 'Name': '工位 001'},
             members={'Enabled': 'boolean', 'Count': 'integer', 'Name': 'string'}),
        dict(name='WorkerCommand', type='struct', writable=True,
             initial={'RequestSequence': 0, 'AcceptedSequence': 0, 'CompletedSequence': 0, 'ResultCode': 0, 'Permit': True},
             members={'RequestSequence': 'integer', 'AcceptedSequence': 'integer', 'CompletedSequence': 'integer',
                      'ResultCode': 'integer', 'Permit': 'boolean'}),
    ])
    data['commands'].append(dict(id='cycle', name='Local fixture cycle', root_tag='WorkerCommand',
                                 permit_member='Permit', timeout_seconds=60))
    for identifier, action in [('sample', 'fixture_sample'), ('plain', 'fixture_plain'), ('command', 'fixture_command')]:
        data['controls'].append(dict(id=identifier, kind='button', label=identifier, action=action))


WORKER_SOURCE = '''
from openhmi.script_worker import propose_command
_base_register = register_worker
def sample(payload, context):
    return {'snapshot': payload['tag_snapshot'], 'user': context['user']}
def plain(payload, context):
    return {'kind': 'command_result', 'command': 'cycle', 'write': {'tag': 'MotorRunning', 'value': False}}
def command(payload, context):
    record('command')
    return propose_command('cycle', {'operator': context['user']})
def register_worker(r):
    _base_register(r)
    r.register_action('fixture_sample', 'Read cached inputs', sample,
        read_tags=['TankLevel', 'WorkerInputs', 'WorkerInputs.Enabled', 'Unknown'])
    r.register_action('fixture_plain', 'Inert JSON', plain, commands=['cycle'])
    r.register_action('fixture_command', 'Propose local command', command, commands=['cycle'])
'''


def check_snapshot(request):
    code, _, reply = request('/api/actions/fixture_sample', {'control_id': 'sample'})
    assert code == 200, reply
    result = reply['result']
    assert result['user'] == 'admin'
    snapshot = result['snapshot']
    assert snapshot['captured_at']
    samples = snapshot['samples']
    assert set(samples) == {'TankLevel', 'WorkerInputs', 'WorkerInputs.Enabled', 'Unknown'}
    assert samples['TankLevel']['quality'] == 'good' and samples['TankLevel']['value'] == 42.0
    root = samples['WorkerInputs']['value']
    assert root == {'Enabled': False, 'Count': 0, 'Name': '工位 001'}
    assert root['Enabled'] is False and type(root['Count']) is int
    assert samples['WorkerInputs.Enabled']['value'] is False
    assert samples['Unknown']['quality'] == 'bad' and samples['Unknown']['value'] is None
    assert samples['Unknown']['quality_reason'] == 'unknown'


def exercise(request):
    check_snapshot(request)
    plain = request('/api/actions/fixture_plain', {'control_id': 'plain'})
    assert plain[0] == 200 and 'transaction' not in plain[2], plain
    assert request('/api/commands')[2]['items'] == []
    assert request('/api/tags')[2]['values']['WorkerCommand']['RequestSequence'] == 0
    assert request('/api/tags')[2]['values']['MotorRunning'] is True
    reply = request('/api/actions/fixture_command', {'control_id': 'command'})
    assert reply[0] == 200 and reply[1]['x-openhmi-audit-status'] == 'succeeded', reply
    transaction = reply[2]['transaction']
    assert transaction['command_id'] == 'cycle' and transaction['sequence'] == 1
    assert transaction['state'] == 'requested'
    assert reply[2]['result'] == {'operator': 'admin'}
    assert reply[1]['x-openhmi-operation-id'] == transaction['operation_id']
    journal = next(row for row in request('/api/activity')[2]['items']
                   if row['operation_id'] == transaction['operation_id'])
    assert journal['status'] == 'succeeded' and journal['actor'] == 'admin'
    assert journal['context']['transaction_id'] == transaction['id']
    assert journal['context']['sequence'] == 1 and len(journal['context']['worker_request_id']) == 32
    assert journal['outcome']['verification'] == 'request_tag_readback'
    assert journal['outcome']['equipment_complete'] is False
    return transaction


def check_retained_command(request, original, *, restarted=False):
    rows = request('/api/commands')[2]['items']
    assert len(rows) == 1
    current = rows[0]
    assert (current['id'], current['sequence'], current['operation_id']) == (
        original['id'], 1, original['operation_id'])
    if restarted:
        assert current['state'] == 'uncertain'
    # Local inputs reset on runtime restart; a replay would change this back to 1.
    assert request('/api/tags')[2]['values']['WorkerCommand']['RequestSequence'] == (0 if restarted else 1)
