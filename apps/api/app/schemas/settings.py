from typing import Optional

from pydantic import BaseModel
from pydantic import Field
from pydantic import model_validator


class ThresholdsConfig(BaseModel):
    phMin: float = Field(default=6.5, ge=0, le=14)
    phMax: float = Field(default=8.5, ge=0, le=14)
    tempMin: float = 20.0
    tempMax: float = 32.0
    turbidityMax: float = Field(default=50.0, ge=0)
    oxygenMin: float = Field(default=4.0, ge=0)

    @model_validator(mode="after")
    def validate_ranges(self):
        if self.phMin >= self.phMax:
            raise ValueError("phMin must be lower than phMax")
        if self.tempMin >= self.tempMax:
            raise ValueError("tempMin must be lower than tempMax")
        return self


class AIConfig(BaseModel):
    inferenceFrequency: int = 15


class NotificationConfig(BaseModel):
    autoAlerts: bool = True
    emailNotifications: bool = False


class SettingsPayload(BaseModel):
    ph_min: Optional[float] = Field(default=None, ge=0, le=14)
    ph_max: Optional[float] = Field(default=None, ge=0, le=14)
    temperature_min: Optional[float] = None
    temperature_max: Optional[float] = None
    oxygen_min: Optional[float] = Field(default=None, ge=0)
    turbidity_max: Optional[float] = Field(default=None, ge=0)
    ammonia_max: Optional[float] = Field(default=None, ge=0)
    nitrite_max: Optional[float] = Field(default=None, ge=0)
    thresholds: Optional[ThresholdsConfig] = None
    aiConfig: Optional[AIConfig] = None
    notifications: Optional[NotificationConfig] = None

    @model_validator(mode="after")
    def validate_ranges(self):
        if self.ph_min is not None and self.ph_max is not None and self.ph_min >= self.ph_max:
            raise ValueError("ph_min must be lower than ph_max")
        if (
            self.temperature_min is not None
            and self.temperature_max is not None
            and self.temperature_min >= self.temperature_max
        ):
            raise ValueError("temperature_min must be lower than temperature_max")
        return self
