"""Source-only ephemeral HMI factory with a trusted computation action."""

from pathlib import Path


def describe_operator(payload, context):
    return {'operator': context['user'], 'revision': context['active_revision'],
            'controls': payload['control_ids']}


def register_worker(registry):
    registry.register_action('describe_operator', 'Describe current operator', describe_operator)


def create_worker_app():
    from openhmi.server import create_app
    return create_app(worker_handlers=Path(__file__))
