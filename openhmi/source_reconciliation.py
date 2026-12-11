"""Revision-fenced source staging; no Apply, driver or executable loading."""
import base64
import hashlib

from .project_models import Project
from .project_diff import digest, differences
from .project_source import referenced_images, validate_image, MAX_IMAGE, MAX_IMAGES
from .projects import RevisionConflict
from .source_merge import source_candidate
from .source_secrets import secret_projection, resolve_secret_references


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
        current = secret_projection(current, request.source.secret_references)
        if request.reconciliation == 'strict' and (request.source.base_revision != state['draft_revision'] or request.source.base_hash != digest(current.model_dump())):
            raise RevisionConflict('Source base no longer matches the draft. Preserve both copies and export a fresh base before reconciliation.')
        if request.source.base_revision > state['draft_revision']:
            raise RevisionConflict('Source base revision is newer than the destination draft')
        candidate, details = source_candidate(request, current, authorize, self.validate)
        if candidate is not None:
            secret_projection(candidate, request.source.secret_references, require_redacted=True)
        return current, candidate, details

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
            current, candidate, details = self.check(request, state, authorize)
            self.storage(self.store._db, request, images)
            return dict(ready=candidate is not None, project_id=state['project_id'], draft_revision=state['draft_revision'],
                active_revision=state['active_revision'], candidate_hash=digest(candidate.model_dump()) if candidate else None,
                candidate_project=candidate.model_dump() if candidate else None,
                changes=differences(current.model_dump(), candidate.model_dump()) if candidate else details.get('changes', []),
                conflicts=details['conflicts'], diagnostics=details['diagnostics'],
                reconciliation=request.reconciliation, image_count=len(images))

    def stage(self, request, images, authorize, identity):
        recoveries = {}

        def prepare(db, current):
            state = self.store.snapshot()
            _, candidate, _ = self.check(request, state, authorize)
            if candidate is None:
                raise RevisionConflict('Resolve source conflicts and validation diagnostics before staging')
            # Resolution occurs under the existing store transaction/revision fence.
            actual = Project.model_validate(current)
            candidate = resolve_secret_references(candidate, actual, request.source.secret_references)
            authorize(candidate, actual)
            self.storage(db, request, images, insert=True)
            self.validate(candidate)
            recoveries['server'] = self.store._recover(db, current, current, state['draft_revision'],
                'Server draft before source stage: ' + request.reason, identity)
            base = request.source.base_project or actual
            base = resolve_secret_references(base, actual, request.source.secret_references).model_dump()
            local = resolve_secret_references(request.source.project, actual, request.source.secret_references).model_dump()
            recoveries['source'] = self.store._recover(db, base, local, request.source.base_revision,
                'Source candidate: ' + request.reason, identity)
            if request.reconciliation == 'merge':
                recoveries['merged'] = self.store._recover(db, current, candidate.model_dump(), state['draft_revision'],
                    'Merged source result: ' + request.reason, identity)
            return candidate

        state = self.store.stage_data(request.expected_revision, prepare,
            origin=dict(source_revision=None, scope='project', reason=request.reason), advance_revision=True)
        return dict(project_id=request.source.project_id, draft_revision=state['draft_revision'],
                    active_revision=state['active_revision'], candidate_hash=digest(secret_projection(Project.model_validate(state['draft']), request.source.secret_references).model_dump()),
                    preserved_recoveries=recoveries)
