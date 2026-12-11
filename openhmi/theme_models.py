"""Bounded presentation settings; semantic status colors stay host-owned."""
from typing import Literal
from pydantic import Field
from .control_models_base import StrictModel


class ThemeProfile(StrictModel):
    version: Literal[1] = 1
    density: Literal['standard', 'dense', 'touch'] = 'standard'
    text_scale: float = Field(default=1.0, ge=0.9, le=1.5, allow_inf_nan=False)
    station_name: str = Field(default='OpenHMI', min_length=1, max_length=60)
