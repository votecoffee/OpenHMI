"""Version-one bounded messages for trusted Python computation workers."""

import json
import math
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator

MAX_FRAME = 256 * 1024
MAX_NODES = 4096
MAX_DEPTH = 16
SAFE_INTEGER = 2 ** 53 - 1
ActionName = Annotated[str, Field(pattern=r'^[a-z][a-z0-9_]{0,99}$')]
RequestId = Annotated[str, Field(pattern=r'^[0-9a-f]{32}$')]
TagAlias = Annotated[str, Field(pattern=r'^[A-Za-z][A-Za-z0-9_.\[\]:-]{0,360}$')]
CommandId = Annotated[str, Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,59}$')]


class ProtocolError(ValueError):
    pass


def json_value(value):
    """Reject Python-only values, nonfinite numbers and excessive JSON structure."""
    stack = [(value, 0)]
    nodes = 0
    text_bytes = 0

    def string_size(text):
        if len(text) > MAX_FRAME:
            raise ValueError('Worker JSON text exceeds byte limit')
        return len(text.encode('utf-8'))

    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError('Worker JSON structure exceeds limits')
        kind = type(item)
        if kind is str:
            text_bytes += string_size(item)
            if text_bytes > MAX_FRAME:
                raise ValueError('Worker JSON text exceeds byte limit')
            continue
        if item is None or kind is bool:
            continue
        if kind is int and abs(item) <= SAFE_INTEGER:
            continue
        if kind is float and math.isfinite(item):
            continue
        if kind is list:
            if nodes + len(stack) + len(item) > MAX_NODES:
                raise ValueError('Worker JSON structure exceeds limits')
            stack.extend((entry, depth + 1) for entry in item)
        elif kind is dict and all(type(key) is str for key in item):
            if nodes + len(stack) + len(item) > MAX_NODES:
                raise ValueError('Worker JSON structure exceeds limits')
            for key in item:
                text_bytes += string_size(key)
                if text_bytes > MAX_FRAME:
                    raise ValueError('Worker JSON text exceeds byte limit')
            stack.extend((entry, depth + 1) for entry in item.values())
        else:
            raise ValueError('Worker values must be finite, interoperable JSON')
    return value


class Message(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    version: int = Field(ge=1, le=1)


class ActionDefinition(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    name: ActionName
    label: str = Field(min_length=1, max_length=100)
    read_tags: list[TagAlias] = Field(default_factory=list, max_length=32)
    commands: list[CommandId] = Field(default_factory=list, max_length=16)

    @field_validator('read_tags')
    @classmethod
    def unique_tags(cls, tags):
        if len(set(tags)) != len(tags):
            raise ValueError('Duplicate worker tag aliases')
        return tags

    @field_validator('commands')
    @classmethod
    def unique_commands(cls, commands):
        if len(set(commands)) != len(commands):
            raise ValueError('Duplicate worker command declarations')
        return commands


class WorkerContext(BaseModel):
    """Correlation/identity snapshot only; it grants no tag or write capability."""
    model_config = ConfigDict(extra='forbid', strict=True)
    project_instance: RequestId
    active_revision: int = Field(ge=1, le=SAFE_INTEGER)
    user: str | None = Field(max_length=200)
    groups: list[Annotated[str, Field(min_length=1, max_length=100)]] = Field(max_length=100)


class Ready(Message):
    kind: Literal['ready']
    actions: list[ActionDefinition] = Field(max_length=100)

    @field_validator('actions')
    @classmethod
    def unique_names(cls, actions):
        if len({action.name for action in actions}) != len(actions):
            raise ValueError('Duplicate worker actions')
        return actions


class StartupError(Message):
    kind: Literal['startup_error']


class Invoke(Message):
    kind: Literal['invoke']
    request_id: RequestId
    action: ActionName
    context: WorkerContext
    payload: Any
    _json_payload = field_validator('payload')(json_value)


class Result(Message):
    kind: Literal['result']
    request_id: RequestId
    value: Any
    _json_result = field_validator('value')(json_value)


class CommandProposal(BaseModel):
    """Explicit worker return type; a JSON dictionary never requests a command."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    command: CommandId
    value: Any = None
    _json_value = field_validator('value')(json_value)


class CommandResult(Message):
    kind: Literal['command_result']
    request_id: RequestId
    command: CommandId
    value: Any
    _json_value = field_validator('value')(json_value)


class Failure(Message):
    kind: Literal['failure']
    request_id: RequestId
    code: Literal['handler_error', 'invalid_result', 'unknown_action']


class Stop(Message):
    kind: Literal['stop']


class Stopped(Message):
    kind: Literal['stopped']


WireMessage = Annotated[Ready | StartupError | Invoke | Result | CommandResult | Failure | Stop | Stopped,
                        Field(discriminator='kind')]
ADAPTER = TypeAdapter(WireMessage)


def encode(message):
    try:
        validated = ADAPTER.validate_python(message.model_dump())
        value = json_value(validated.model_dump())
        raw = json.dumps(value, ensure_ascii=False, allow_nan=False,
                         separators=(',', ':')).encode('utf-8')
    except (ValueError, TypeError, RecursionError, UnicodeError) as error:
        raise ProtocolError('Invalid worker message') from error
    if not 0 < len(raw) <= MAX_FRAME:
        raise ProtocolError('Worker frame exceeds byte limit')
    return raw


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError('Duplicate worker JSON key')
        result[key] = value
    return result


def decode(raw):
    if not 0 < len(raw) <= MAX_FRAME:
        raise ProtocolError('Worker frame exceeds byte limit')
    try:
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_object)
        json_value(value)
        return ADAPTER.validate_python(value)
    except (ValueError, TypeError, RecursionError, UnicodeError) as error:
        raise ProtocolError('Invalid worker message') from error
