"""Strict HTTP status and explicit Python-worker recovery contracts."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .script_protocol import ActionDefinition, RequestId, SAFE_INTEGER


class WorkerRecoveryRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    project_instance: RequestId
    expected_revision: int = Field(ge=1, le=SAFE_INTEGER)
    expected_attempts: int = Field(ge=0, le=11)
    reason: str = Field(default='', max_length=500)


class WorkerStatus(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    project_instance: RequestId
    active_revision: int = Field(ge=1, le=SAFE_INTEGER)
    phase: Literal['stopped', 'starting', 'ready', 'busy', 'fault', 'closed']
    actions: list[ActionDefinition] = Field(max_length=100)
    catalog: list[ActionDefinition] = Field(max_length=100)
    attempts: int = Field(ge=0, le=11)
    restart_limit: int = Field(ge=0, le=10)
    remaining_attempts: int = Field(ge=0, le=11)
    retry_at: float = Field(ge=0, allow_inf_nan=False)
    retry_after_seconds: float = Field(ge=0, le=30, allow_inf_nan=False)
    can_restart: bool
    source_sha256: str | None = Field(pattern=r'^[0-9a-f]{64}$')
    request_id: RequestId | None
    error: str | None = Field(max_length=500)
    startup_error: str | None = Field(max_length=500)
    recovery_error: str | None = Field(max_length=500)

    @model_validator(mode='after')
    def coherent(self):
        if self.remaining_attempts != max(0, self.restart_limit + 1 - self.attempts):
            raise ValueError('Inconsistent worker budget')
        if self.phase == 'busy' and self.request_id is None:
            raise ValueError('Busy worker requires its request identity')
        if self.can_restart and (self.phase != 'fault' or not self.remaining_attempts
                                 or self.retry_after_seconds > 0 or self.source_sha256 is None or self.recovery_error):
            raise ValueError('Worker is not eligible for recovery')
        for catalog in (self.actions, self.catalog):
            if len({item.name for item in catalog}) != len(catalog):
                raise ValueError('Duplicate worker actions')
        return self
