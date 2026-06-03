from typing import Optional

from pydantic import BaseModel


class ThresholdsConfig(BaseModel):
    phMin: float = 6.5
    phMax: float = 8.5
    tempMin: float = 20.0
    tempMax: float = 32.0
    turbidityMax: float = 50.0
    oxygenMin: float = 4.0


class AIConfig(BaseModel):
    inferenceFrequency: int = 15


class NotificationConfig(BaseModel):
    autoAlerts: bool = True
    emailNotifications: bool = False


class SettingsPayload(BaseModel):
    ph_min: Optional[float] = None
    ph_max: Optional[float] = None
    temperature_min: Optional[float] = None
    temperature_max: Optional[float] = None
    oxygen_min: Optional[float] = None
    turbidity_max: Optional[float] = None
    ammonia_max: Optional[float] = None
    nitrite_max: Optional[float] = None
    thresholds: Optional[ThresholdsConfig] = None
    aiConfig: Optional[AIConfig] = None
    notifications: Optional[NotificationConfig] = None
