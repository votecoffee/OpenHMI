"""Read-only, detached tag inputs for an already authorized computation action."""

from typing import Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .alarms import utc_now
from .script_protocol import json_value


class WorkerTagSample(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    value: Any
    quality: Literal['good', 'bad', 'stale', 'pending']
    timestamp: str | None = Field(max_length=64)
    age_seconds: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    quality_reason: str | None = Field(default=None, max_length=100)
    error: str | None = Field(default=None, max_length=500)
    _json_value = field_validator('value')(json_value)


def capture_samples(driver, aliases):
    """No reads, scan demand, writes, retries, or runtime objects cross this boundary.

    The caller holds the project/Apply guard and has authorized the action. The
    runtime owns freshness; unavailable inputs remain explicit and have no value.
    RuntimeDriver.sample_snapshot returns independent copies under its state lock.
    """
    cached = driver.sample_snapshot()
    samples = {}
    try:
        for alias in aliases:
            sample = cached.get(alias)
            if sample is None:
                item = dict(value=None, quality='bad', timestamp=None,
                            quality_reason='unknown', error='Logical tag is not available')
            else:
                item = {key: sample[key] for key in ('quality', 'timestamp', 'age_seconds', 'quality_reason')
                        if key in sample}
                # Error details are display-only and bounded independently of values.
                item['error'] = str(sample['error'])[:500] if sample.get('error') is not None else None
                item['value'] = sample.get('value') if sample['quality'] == 'good' else None
            samples[alias] = WorkerTagSample.model_validate(item).model_dump(exclude_unset=True)
    except (ValidationError, ValueError, TypeError, KeyError, RecursionError) as error:
        raise HTTPException(503, 'Tag snapshot is not valid bounded worker data; no action was dispatched') from error
    return dict(captured_at=utc_now(), samples=samples)
