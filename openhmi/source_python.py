"""Optional author-owned Python files; copy for review, never import or activate."""
import hashlib
from pathlib import Path
import stat
from typing import Literal

from pydantic import Field
from .control_models_base import StrictModel
from .project_diff import digest
from .project_source import json_bytes, read_json

MAX_PYTHON = 1024 * 1024
INVENTORY = 'python.openhmi.json'
ROLES = {'handlers': 'python/handlers.py', 'worker-handlers': 'python/worker-handlers.py'}


class PythonSourceError(ValueError):
    def __init__(self, message, file=INVENTORY, *, line=None, column=None):
        super().__init__(message)
        self.file, self.line, self.column = file, line, column

    def diagnostic(self):
        return dict(code='source.python', severity='error', file=self.file,
                    message=str(self), **({'line': self.line, 'column': self.column} if self.line else {}))


class PythonInventory(StrictModel):
    format: Literal['openhmi.source.python'] = 'openhmi.source.python'
    version: Literal[1] = 1
    project_id: str = Field(pattern=r'^[a-f0-9]{32}$')
    files: dict[Literal['handlers', 'worker-handlers'], str] = Field(min_length=1, max_length=2)


def no_links(path):
    """Reject links/reparse ancestors before opening explicitly owned files."""
    for part in (path, *path.parents):
        if part.exists() or part.is_symlink():
            info = part.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise PythonSourceError('Python source paths must not contain links or reparse points')


def module_bytes(path, relative):
    path = Path(path).absolute()
    no_links(path)
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise PythonSourceError('Python source must be a regular file', relative)
        with path.open('rb') as stream:
            raw = stream.read(MAX_PYTHON + 1)
    except OSError as error:
        raise PythonSourceError('Declared Python module is missing or unreadable', relative) from error
    if len(raw) > MAX_PYTHON:
        raise PythonSourceError('Python module exceeds 1 MiB', relative)
    try:
        # Bytes let Python honor the original coding declaration/BOM and CRLF.
        # Compilation never imports dependencies or executes module code.
        compile(raw, relative, 'exec', dont_inherit=True)
    except (SyntaxError, ValueError, RecursionError) as error:
        raise PythonSourceError('Python syntax is invalid for this interpreter', relative,
            line=getattr(error, 'lineno', None), column=getattr(error, 'offset', None)) from error
    return raw


def export_python(project_id, *, handlers=None, worker_handlers=None):
    supplied = {'handlers': handlers, 'worker-handlers': worker_handlers}
    files = {role: ROLES[role] for role, path in supplied.items() if path is not None}
    if not files:
        return {}
    payloads = {relative: module_bytes(supplied[role], relative) for role, relative in files.items()}
    payloads[INVENTORY] = json_bytes(PythonInventory(project_id=project_id, files=files).model_dump())
    return payloads


def read_python(directory, project_id):
    root = Path(directory).absolute()
    manifest = root / INVENTORY
    if not manifest.exists() and not manifest.is_symlink():
        return {}
    no_links(manifest)
    if not stat.S_ISREG(manifest.stat().st_mode):
        raise PythonSourceError('Python inventory must be a regular file')
    try:
        with manifest.open('rb') as stream:
            data = read_json(stream.read(8193), max_bytes=8192)
        inventory = PythonInventory.model_validate(data)
    except (ValueError, TypeError, RecursionError) as error:
        raise PythonSourceError('Python inventory schema or JSON is invalid') from error
    if inventory.project_id != project_id or any(ROLES[role] != path for role, path in inventory.files.items()):
        raise PythonSourceError('Python inventory identity or role path does not match the project')
    return {role: module_bytes(root / relative, relative) for role, relative in inventory.files.items()}


def extract_python(directory, destination):
    from .project_source import read_source
    source = read_source(directory)
    files = read_python(directory, source.project_id)
    if not files:
        raise PythonSourceError('Source has no declared Python files to extract')
    target = Path(destination).absolute()
    no_links(target)
    if target.exists():
        raise PythonSourceError('Python review destination must not already exist')
    receipt = dict(format='openhmi.source.python-review', version=1, project_id=source.project_id,
        source_version=source.version, base_revision=source.base_revision,
        source_hash=digest(source.model_dump()), files={role: dict(path=Path(ROLES[role]).name,
            sha256=hashlib.sha256(raw).hexdigest(), size=len(raw)) for role, raw in files.items()})
    target.mkdir()
    for role, raw in files.items():
        with (target / Path(ROLES[role]).name).open('xb') as stream:
            stream.write(raw)
    with (target / 'review.openhmi.json').open('xb') as stream:
        stream.write(json_bytes(receipt))
    return receipt
