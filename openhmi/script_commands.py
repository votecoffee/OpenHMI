"""Parent-only command submission after worker completion and identity checks."""

from fastapi import HTTPException


def submit_proposal(proposal, declared, http, security, project, commands, ticket):
    # Caller holds the project/Apply lock and has reauthorized the original
    # binding/operator/revision. Never accept a physical address or bypass the
    # durable command service's permit, quality, channel and transaction rules.
    if proposal.command not in declared:
        raise HTTPException(403, 'Python action did not declare this command')
    definition = next((item for item in project.get('commands', []) if item['id'] == proposal.command), None)
    if definition is None:
        raise HTTPException(409, 'Proposed command is not defined in the applied project')
    security.require(http, 'runtime.operate', definition['security_groups'])
    ticket.confirm(worker_result_received=True)
    return commands.submit(definition, ticket)
