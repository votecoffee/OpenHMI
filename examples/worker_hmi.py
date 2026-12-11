"""Source-only ephemeral HMI factory with a trusted computation action."""

from pathlib import Path


def describe_operator(payload, context):
    return {'operator': context['user'], 'revision': context['active_revision'],
            'controls': payload['control_ids']}


def describe_tank(payload, context):
    sample = payload['tag_snapshot']['samples']['TankLevel']
    return {'level': sample['value'] if sample['quality'] == 'good' else None,
            'quality': sample['quality']}


def register_worker(registry):
    registry.register_action('describe_operator', 'Describe current operator', describe_operator)
    registry.register_action('describe_tank', 'Describe cached tank level', describe_tank,
                             read_tags=['TankLevel'])


def create_worker_app():
    from openhmi.server import create_app
    return create_app(worker_handlers=Path(__file__))
