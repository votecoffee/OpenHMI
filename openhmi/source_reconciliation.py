"""Revision-fenced source staging; no Apply, driver or executable loading."""
import base64
import hashlib

from .project_models import Project
from .project_diff import digest, differences
from .project_source import referenced_images, validate_image, MAX_IMAGE, MAX_IMAGES
from .projects import RevisionConflict


def checked_images(request):
    source = request.source
    if source.assets.keys() != referenced_images(source.project) or request.images.keys() != source.assets.keys():
        raise ValueError('Source image declarations, references and payloads must match')
    result, total = {}, 0
    for identifier, asset in source.assets.items():
        if len(identifier) != 64 or any(c not in '0123456789abcdef' for c in identifier) or asset.path != f'assets/{identifier}.webp':
            raise ValueError('Source assets require content-addressed relative paths')
        encoded = request.images[identifier]
        if len(encoded) > (MAX_IMAGE + 2) // 3 * 4:
            raise ValueError('Source image exceeds encoded size limit')
        raw = base64.b64decode(encoded, validate=True)
        total += len(raw)
        if total > MAX_IMAGES:
            raise ValueError('Source images exceed storage budget')
        validate_image(identifier, raw)
        result[identifier] = raw
    return result


class SourceReconciliation:
    def __init__(self, store, validate):
        self.store, self.validate = store, validate

    def check(self, request, state, authorize):
        if request.source.project_id != state['project_id']:
            raise RevisionConflict('Source belongs to a different project')
        self.store.check_revision(state, request.expected_revision)
        current = Project.model_validate(state['draft'])
        if request.source.base_revision != state['draft_revision'] or request.source.base_hash != digest(current.model_dump()):
            raise RevisionConflict('Source base no longer matches the draft. Preserve both copies and export a fresh base before reconciliation.')
        authorize(request.source.project, current)
        self.validate(request.source.project, supplied_images=request.source.assets)
        return current

    def storage(self, db, request, images, *, insert=False):
        total = db.execute('SELECT COALESCE(SUM(length(data)),0) FROM canvas_image').fetchone()[0]
        for identifier, raw in images.items():
            existing = db.execute('SELECT data FROM canvas_image WHERE id=?', (identifier,)).fetchone()
            if existing:
                if hashlib.sha256(existing[0]).hexdigest() != identifier:
                    raise ValueError('Existing destination image failed its integrity check')
                continue
            total += len(raw)
            if total > MAX_IMAGES:
                raise ValueError('Destination canvas images exceed storage budget')
            if insert:
                db.execute('INSERT INTO canvas_image(id,media_type,data,name) VALUES(?,?,?,?)',
                    (identifier, 'image/webp', raw, request.source.assets[identifier].name))

    def preview(self, request, images, authorize):
        with self.store._lock:
            state = self.store.snapshot()
            current = self.check(request, state, authorize)
            self.storage(self.store._db, request, images)
            return dict(ready=True, project_id=state['project_id'], draft_revision=state['draft_revision'],
                active_revision=state['active_revision'], candidate_hash=digest(request.source.project.model_dump()),
                changes=differences(current.model_dump(), request.source.project.model_dump()), image_count=len(images))

    def stage(self, request, images, authorize, identity):
        recoveries = {}

        def prepare(db, current):
            state = self.store.snapshot()
            self.check(request, state, authorize)
            self.storage(db, request, images, insert=True)
            self.validate(request.source.project)
            recoveries['server'] = self.store._recover(db, current, current, state['draft_revision'],
                'Server draft before source stage: ' + request.reason, identity)
            recoveries['source'] = self.store._recover(db, current, request.source.project.model_dump(), state['draft_revision'],
                'Source candidate: ' + request.reason, identity)
            return request.source.project

        state = self.store.stage_data(request.expected_revision, prepare,
            origin=dict(source_revision=None, scope='project', reason=request.reason), advance_revision=True)
        return dict(project_id=request.source.project_id, draft_revision=state['draft_revision'],
                    active_revision=state['active_revision'], candidate_hash=digest(state['draft']),
                    preserved_recoveries=recoveries)
