"""Deterministic configuration source; reads never construct a runtime or store."""
from contextlib import closing
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from typing import Annotated, Literal

from fastapi import HTTPException
from PIL import Image
from pydantic import Field, ValidationError, model_validator, model_serializer

from .control_models_base import StrictModel
from .project_models import Project
from .project_diff import digest
from .control_packages import image_ids
from .project_validation import create_binding_validator
from .source_secrets import secret_projection

MAX_SOURCE = 16 * 1024 * 1024
MAX_IMAGE = 8 * 1024 * 1024
MAX_IMAGES = 48 * 1024 * 1024
DependencyName = Annotated[str, Field(min_length=1, max_length=100)]
SecretTagName = Annotated[str, Field(pattern=r'^[A-Za-z][A-Za-z0-9_.\[\]:-]{0,199}$')]
SOURCE_ATTRIBUTES = b'/.gitattributes text eol=lf\n/project.openhmi.json text eol=lf\n/assets/*.webp binary\n'


class SourceConflict(ValueError):
    """Unresolved source-control conflict; neither side should be discarded."""

    def __init__(self, line, column):
        self.line, self.column = line, column
        super().__init__(f'Unresolved Git conflict markers at line {line}. Preserve both versions and resolve the source before validation or preparation.')


class SourceAsset(StrictModel):
    path: str = Field(max_length=100)
    name: str = Field(default='', max_length=100)
    media_type: Literal['image/webp'] = 'image/webp'


class ProjectSource(StrictModel):
    format: Literal['openhmi.source']
    version: int = Field(ge=1, le=3)
    project_id: str = Field(pattern=r'^[a-f0-9]{32}$')
    base_revision: int = Field(ge=1, le=9223372036854775807)
    base_hash: str = Field(pattern=r'^[a-f0-9]{64}$')
    project: Project
    base_project: Project | None = None
    assets: dict[str, SourceAsset] = Field(default_factory=dict, max_length=1000)
    security_groups: list[DependencyName] = Field(default_factory=list, max_length=100)
    actions: list[DependencyName] = Field(default_factory=list, max_length=1000)
    secret_references: dict[SecretTagName, Literal['destination-tag-initial']] = Field(default_factory=dict, max_length=5000)

    @model_serializer(mode='wrap')
    def serialize(self, handler):
        data = handler(self)
        if not self.secret_references:
            data.pop('secret_references', None)  # Keep v1/v2 wire shape compatible.
        return data

    @model_validator(mode='after')
    def unique_dependencies(self):
        if self.version >= 2:
            if self.base_project is None or digest(self.base_project.model_dump()) != self.base_hash:
                raise ValueError('Source v2/v3 requires a base snapshot matching base_hash')
        elif self.base_project is not None:
            raise ValueError('Source v1 cannot carry a merge base; export v2 for three-way reconciliation')
        if self.version == 3:
            if not self.secret_references:
                raise ValueError('Source v3 requires explicit secret references')
            secret_projection(self.project, self.secret_references, require_redacted=True)
            secret_projection(self.base_project, self.secret_references, require_redacted=True)
        elif self.secret_references:
            raise ValueError('Secret references require source v3')
        if len(set(self.security_groups)) != len(self.security_groups) or len(set(self.actions)) != len(self.actions):
            raise ValueError('Source dependency names must be unique')
        return self


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def read_json(raw, *, max_bytes=MAX_SOURCE):
    if len(raw) > max_bytes:
        raise ValueError('Source JSON exceeds its byte limit')
    if raw.startswith(b'\xef\xbb\xbf'):
        raise ValueError('Use UTF-8 JSON without BOM')
    for number, line in enumerate(raw.splitlines(), 1):
        marker = line.lstrip(b' \t')
        if marker == b'=======' or marker.startswith((b'<<<<<<< ', b'>>>>>>> ', b'||||||| ')):
            raise SourceConflict(number, len(line) - len(marker) + 1)

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON property: ' + key)
            result[key] = value
        return result

    def finite(value):
        raise ValueError('Non-finite JSON number: ' + value)

    def real(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError('JSON number exceeds finite numeric range')
        return number

    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=finite, parse_float=real)


def referenced_images(project):
    data = project.model_dump()
    result = image_ids(data['controls'], data['layout'], data['faceplates'])
    for screen in data['screens']:
        result.update(image_ids(screen['controls'], screen['layout'], []))
    return result


def validate_image(identifier, raw):
    if len(raw) > MAX_IMAGE or hashlib.sha256(raw).hexdigest() != identifier:
        raise ValueError('Source image hash or size differs')
    try:
        with Image.open(BytesIO(raw), formats=['WEBP']) as image:
            if max(image.size) > 4096 or getattr(image, 'n_frames', 1) != 1:
                raise ValueError('Use a single WebP image no larger than 4096 pixels per side')
            image.load()
    except Image.DecompressionBombError as error:
        raise ValueError('Source image exceeds decoded size limits') from error


def validate_bindings(source):
    """Reuse runtime rules against declared names, without resolving code/accounts."""
    groups = [{'name': name} for name in source.security_groups]
    security = SimpleNamespace(snapshot=lambda: {'groups': groups}, legend=lambda: groups)
    application = SimpleNamespace(actions=lambda: [{'name': name} for name in source.actions])
    images = SimpleNamespace(validate=lambda project, supplied: None)
    create_binding_validator(application, security, images, Path(__file__).parent / 'web')(
        source.project, supplied_images=source.assets)


def read_source_files(directory):
    from .source_python import read_python
    root = Path(directory).resolve(strict=True)
    manifest = root / 'project.openhmi.json'
    if manifest.is_symlink() or manifest.resolve().parent != root:
        raise ValueError('Source manifest must be a regular file inside its directory')
    with manifest.open('rb') as stream:
        data = read_json(stream.read(MAX_SOURCE + 1))
    source = ProjectSource.model_validate(data)
    if source.assets.keys() != referenced_images(source.project):
        raise ValueError('Source asset manifest must match referenced images exactly')
    total, images = 0, {}
    for identifier, asset in source.assets.items():
        if len(identifier) != 64 or any(c not in '0123456789abcdef' for c in identifier) or asset.path != f'assets/{identifier}.webp':
            raise ValueError('Source assets require content-addressed relative paths')
        path = root / asset.path
        if path.is_symlink() or path.parent.is_symlink() or path.resolve().parent != root / 'assets':
            raise ValueError('Source assets must stay inside their directory without links')
        with path.open('rb') as stream:
            raw = stream.read(MAX_IMAGE + 1)
        total += len(raw)
        if total > MAX_IMAGES:
            raise ValueError('Source images exceed 48 MiB')
        validate_image(identifier, raw)
        images[identifier] = raw
    validate_bindings(source)
    read_python(directory, source.project_id)
    return source, images


def read_source(directory):
    return read_source_files(directory)[0]


def export_source(database, directory, *, secret_tags=(), handlers=None, worker_handlers=None):
    """Read one SQLite transaction; never migrate, configure or apply a project."""
    path = Path(database).resolve(strict=True)
    target = Path(directory).absolute()
    if target.exists() or target.is_symlink():
        raise ValueError('Export destination must not already exist')
    payloads = {}
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=2)) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        row = db.execute('SELECT state FROM project WHERE id=1 AND length(CAST(state AS BLOB))<=?', (MAX_SOURCE,)).fetchone()
        if not row:
            raise ValueError('Missing or oversized project state')
        state = read_json(row[0].encode('utf-8'))
        project = Project.model_validate(state['draft'])
        project_id = db.execute('SELECT project_id FROM project_storage WHERE id=1').fetchone()[0]
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        groups = sorted(row[0] for row in db.execute('SELECT name FROM security_group')) if 'security_group' in tables else []
        references = {name: 'destination-tag-initial' for name in secret_tags}
        if len(references) != len(secret_tags):
            raise ValueError('Secret tag names must be unique')
        project = secret_projection(project, references)
        data = project.model_dump()
        controls = [*data['controls'], *(c for s in data['screens'] for c in s['controls']),
                    *(c for f in data['faceplates'] for c in f['controls'])]
        actions = sorted({c['action'] for c in controls if c['kind'] == 'button' and c.get('mode') == 'python'})
        assets = {}
        total = 0
        for identifier in sorted(referenced_images(project)):
            row = db.execute('SELECT data,name,media_type FROM canvas_image WHERE id=? AND length(data)<=? AND length(name)<=100', (identifier, MAX_IMAGE)).fetchone()
            if not row:
                raise ValueError('Missing or oversized project image')
            raw, name, media_type = row
            validate_image(identifier, raw)
            total += len(raw)
            if total > MAX_IMAGES:
                raise ValueError('Source images exceed 48 MiB')
            assets[identifier] = SourceAsset(path=f'assets/{identifier}.webp', name=name, media_type=media_type)
            payloads[f'assets/{identifier}.webp'] = raw
        source = ProjectSource(format='openhmi.source', version=3 if references else 2, project_id=project_id,
            base_revision=state['draft_revision'], base_hash=digest(data), project=project,
            base_project=project.model_copy(deep=True),
            assets=assets, security_groups=groups, actions=actions, secret_references=references)
        validate_bindings(source)
    payloads['project.openhmi.json'] = json_bytes(source.model_dump())
    payloads['.gitattributes'] = SOURCE_ATTRIBUTES
    from .source_python import export_python
    payloads.update(export_python(source.project_id, handlers=handlers, worker_handlers=worker_handlers))
    if 'python.openhmi.json' in payloads:
        payloads['.gitattributes'] += b'/python.openhmi.json text eol=lf\n'
    if len(payloads['project.openhmi.json']) > MAX_SOURCE:
        raise ValueError('Source JSON exceeds 16 MiB')
    target.mkdir()  # Exclusive new directory; never overwrite user files/Python.
    if assets:
        (target / 'assets').mkdir()
    if 'python.openhmi.json' in payloads:
        (target / 'python').mkdir()
    for relative, raw in payloads.items():
        with (target / relative).open('xb') as stream:
            stream.write(raw)
    return source


def source_diagnostics(directory):
    from .source_python import PythonSourceError
    file = 'project.openhmi.json'
    try:
        source = read_source(directory)
        return {'version': 1, 'valid': True, 'scope': 'offline-declared-context', 'diagnostics': [],
                'project_id': source.project_id, 'base_revision': source.base_revision}
    except PythonSourceError as error:
        diagnostics = [error.diagnostic()]
    except SourceConflict as error:
        diagnostics = [dict(code='source.conflict', severity='error', file=file,
                            line=error.line, column=error.column, message=str(error))]
    except ValidationError as error:
        diagnostics = []
        for item in error.errors(include_input=False, include_url=False):
            diagnostics.append(dict(code='source.schema', severity='error', file=file,
                location=list(item['loc']), message=item['msg']))
    except HTTPException as error:
        diagnostics = [dict(code='source.binding', severity='error', file=file, message=str(error.detail))]
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        diagnostics = [dict(code='source.invalid', severity='error', file=file, message=str(error))]
    return {'version': 1, 'valid': False, 'scope': 'offline-declared-context', 'diagnostics': diagnostics}
