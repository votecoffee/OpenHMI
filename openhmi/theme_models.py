"""Bounded presentation settings; semantic status colors stay host-owned."""
from typing import Literal
from pydantic import Field, model_serializer
from .control_models_base import StrictModel


class ThemeProfile(StrictModel):
    version: Literal[1] = 1
    density: Literal['standard', 'dense', 'touch'] = 'standard'
    surface: Literal['standard', 'light'] = 'standard'
    text_scale: float = Field(default=1.0, ge=0.9, le=1.5, allow_inf_nan=False)
    station_name: str = Field(default='OpenHMI', min_length=1, max_length=60)

    @model_serializer(mode='wrap')
    def serialize(self, handler):
        data = handler(self)
        if self.surface == 'standard':
            data.pop('surface', None)  # Preserve existing theme source hashes.
        return data
