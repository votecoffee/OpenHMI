"""Bounded assets and atomic, draft-only portable control import/export."""
import base64
import hashlib
import json
from io import BytesIO

from PIL import Image

from .canvas import MAX_IMAGE, MAX_PROJECT_IMAGES
from .control_package_models import MAX_PACKAGE, ControlPackage
from .control_packages import export_fragment, prepare_fragment, image_ids, dependencies


def checked_assets(package):
    serialize(package)
    controls = [item.model_dump() for item in package.controls]
    templates = [item.model_dump() for item in package.faceplates]
    tags, groups, connections = dependencies(controls, templates)
    if tags != package.tags.keys() or groups != set(package.security_groups) or connections!=set(package.connections):
        raise ValueError('Package dependencies do not match its controls')
    if {item['template'] for item in controls if item['kind']=='faceplate'} != {item['id'] for item in templates}:
        raise ValueError('Package faceplate dependency set differs')
    if image_ids(controls, package.layout.model_dump() if package.layout else None, templates) != package.images.keys():
        raise ValueError('Package image dependency set differs')
    result = {}
    for identifier, encoded in package.images.items():
        if len(identifier)!=64 or any(c not in '0123456789abcdef' for c in identifier) or len(encoded)>12*1024*1024:
            raise ValueError('Invalid packaged image identity or size')
        raw = base64.b64decode(encoded,validate=True)
        if len(raw)>MAX_IMAGE or hashlib.sha256(raw).hexdigest()!=identifier:
            raise ValueError('Packaged image hash or size differs')
        try:
            with Image.open(BytesIO(raw),formats=['WEBP']) as image:
                if max(image.size)>4096 or getattr(image,'n_frames',1)!=1:
                    raise ValueError('Invalid packaged image dimensions or frames')
                image.load()
        except Image.DecompressionBombError as error:
            raise ValueError('Packaged image exceeds decoded size limits') from error
        result[identifier]=raw
    return result


def serialize(package):
    raw=json.dumps(package.model_dump(),ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
    if len(raw)>MAX_PACKAGE:
        raise ValueError('Control package exceeds 16 MiB')
    return raw


class ControlPackages:
    def __init__(self,store,images,security,validate):
        self.store,self.images,self.security,self.validate=store,images,security,validate

    def export(self,request):
        with self.store._lock:
            state=self.store.snapshot()
            self.store.check_revision(state,request.expected_revision)
            package=export_fragment(state['draft'],request.screen,request.selected_ids)
            identifiers=image_ids([item.model_dump() for item in package.controls],
                package.layout.model_dump() if package.layout else None,[item.model_dump() for item in package.faceplates])
            for identifier in identifiers:
                image=self.images.get(identifier)
                if image is None:
                    raise ValueError('Selected image is missing')
                package.images[identifier]=base64.b64encode(image[1]).decode('ascii')
            package=ControlPackage.model_validate(package.model_dump())
            checked_assets(package)
            return serialize(package)

    def prepare(self,request,project,assets):
        known_groups={item['name'] for item in self.security.snapshot()['groups']}
        candidate,ids,problems=prepare_fragment(request.package,project,request,known_groups)
        if candidate is not None:
            self.validate(candidate,supplied_images=set(assets))
        return candidate,ids,problems

    def preview(self,request):
        assets=checked_assets(request.package)
        with self.store._lock:
            state=self.store.snapshot()
            self.store.check_revision(state,request.expected_revision)
            self.check_storage(self.store._db,assets)
            candidate,ids,problems=self.prepare(request,state['draft'],assets)
        return dict(ready=candidate is not None,unresolved=problems,control_count=len(request.package.controls),
                    image_count=len(assets),draft_revision=state['draft_revision'])

    def check_storage(self,db,assets,*,insert=False):
        total=db.execute('SELECT COALESCE(SUM(length(data)),0) FROM canvas_image').fetchone()[0]
        for identifier,data in assets.items():
            existing=db.execute('SELECT data FROM canvas_image WHERE id=?',(identifier,)).fetchone()
            if existing:
                if hashlib.sha256(existing[0]).hexdigest()!=identifier:
                    raise ValueError('Existing destination image failed its integrity check')
            else:
                total+=len(data)
                if total>MAX_PROJECT_IMAGES:
                    raise ValueError('Project canvas images exceed the storage budget')
                if insert:
                    db.execute('INSERT INTO canvas_image(id,media_type,data,name) VALUES(?,?,?,?)',
                               (identifier,'image/webp',data,'Imported control asset'))

    def stage(self,request):
        assets=checked_assets(request.package)
        def prepare(db,project):
            candidate,ids,problems=self.prepare(request,project,assets)
            if problems:
                raise ValueError('Resolve tag/security-group mappings before staging the package')
            self.check_storage(db,assets,insert=True)
            self.validate(candidate)
            return candidate
        return self.store.stage_data(request.expected_revision,prepare)
