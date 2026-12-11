"""Source-only references to destination string-tag initials; never a secret vault."""
from .project_models import Project


def secret_projection(project, references, *, require_redacted=False):
    """Copy and mask only explicit supported targets, without mutating the input."""
    data = project.model_dump()
    tags = {tag['name']: tag for tag in data['tags']}
    for name in references:
        tag = tags.get(name)
        if tag is None or tag['type'] != 'string' or not isinstance(tag['initial'], str):
            raise ValueError('Secret references require existing string tags with string initial values')
        if require_redacted and tag['initial'] != '':
            raise ValueError('Referenced initial values must be empty placeholders in both source snapshots')
        tag['initial'] = ''
    return Project.model_validate(data)


def resolve_secret_references(project, current, references):
    """Read only the revision-fenced destination draft, not files or environment."""
    secret_projection(project, references, require_redacted=True)
    secret_projection(current, references)
    values = {tag.name: tag.initial for tag in current.tags}
    data = project.model_dump()
    for tag in data['tags']:
        if tag['name'] in references:
            tag['initial'] = values[tag['name']]
    return Project.model_validate(data)
