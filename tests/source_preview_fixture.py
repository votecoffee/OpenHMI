"""Synthetic browser request encoder using the actual source/Pydantic contract."""
from copy import deepcopy
from io import BytesIO
import base64
import hashlib
import json
import sys

from PIL import Image
from openhmi.project_models import Project
from openhmi.project_source import ProjectSource, SourceAsset
from openhmi.project_diff import digest
from openhmi.source_transfer import SourceRequest
from openhmi.source_secrets import secret_projection


def request(data):
    state = data['state']
    base = Project.model_validate(state['draft'])
    project = deepcopy(data['project'])
    assets, images = {}, {}
    if data.get('image'):
        raw = BytesIO(); Image.new('RGB', (16, 12), '#888888').save(raw, format='WEBP')
        identifier = hashlib.sha256(raw.getvalue()).hexdigest()
        assets[identifier] = SourceAsset(path=f'assets/{identifier}.webp', name='Synthetic preview image')
        images[identifier] = base64.b64encode(raw.getvalue()).decode('ascii')
        project['controls'].append(dict(kind='image', id='photo', label='Preview machine', image=identifier))
    references = {name: 'destination-tag-initial' for name in data.get('secret_tags', [])}
    base = secret_projection(base, references)
    project = secret_projection(Project.model_validate(project), references)
    source = ProjectSource(format='openhmi.source', version=3 if references else 2, project_id=state['project_id'],
        base_revision=state['draft_revision'], base_hash=digest(base.model_dump()), base_project=base,
        project=project, assets=assets, secret_references=references)
    return SourceRequest(source=source, project_instance=state['project_instance'], expected_revision=state['draft_revision'],
                         reason='Synthetic source preview', images=images).model_dump()


if __name__ == '__main__':
    print(json.dumps(request(json.load(sys.stdin)), ensure_ascii=False))
