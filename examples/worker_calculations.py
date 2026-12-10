"""Source-only computation-worker demonstration: python -m examples.worker_calculations."""


def scale(payload, context):
    return {'scaled': payload['value'] * payload['factor'],
            'source_revision': context['active_revision']}


def register_worker(registry):
    registry.register_action('scale', 'Scale a supplied value', scale)


if __name__ == '__main__':
    from pathlib import Path
    import uuid

    from openhmi.script_host import ScriptHost

    context = dict(project_instance=uuid.uuid4().hex, active_revision=1, user=None, groups=[])
    with ScriptHost(Path(__file__)) as host:
        print(host.invoke('scale', {'value': 12.5, 'factor': 2.0}, context))
