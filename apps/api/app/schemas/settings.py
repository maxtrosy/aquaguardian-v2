from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# Todo es opcional: se guarda solo lo que llega. Que un minimo no supere a su maximo se
# revisa en settings_service, despues de combinar el cambio con lo que ya estaba guardado.

class _Partial(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)


class ThresholdsConfig(_Partial):
    phMin: Optional[float] = Field(default=None, ge=0, le=14)
    phMax: Optional[float] = Field(default=None, ge=0, le=14)
    tempMin: Optional[float] = Field(default=None, ge=-5, le=45)
    tempMax: Optional[float] = Field(default=None, ge=-5, le=45)
    turbidityMax: Optional[float] = Field(default=None, ge=0, le=10_000)
    oxygenMin: Optional[float] = Field(default=None, ge=0, le=50)


class AIConfig(_Partial):
    inferenceFrequency: Optional[int] = Field(default=None, ge=1, le=1440, description="Minutes between readings")


class NotificationConfig(_Partial):
    autoAlerts: Optional[bool] = None
    emailNotifications: Optional[bool] = None


class SettingsPayload(_Partial):
    ph_min: Optional[float] = Field(default=None, ge=0, le=14)
    ph_max: Optional[float] = Field(default=None, ge=0, le=14)
    temperature_min: Optional[float] = Field(default=None, ge=-5, le=45)
    temperature_max: Optional[float] = Field(default=None, ge=-5, le=45)
    oxygen_min: Optional[float] = Field(default=None, ge=0, le=50)
    turbidity_max: Optional[float] = Field(default=None, ge=0, le=10_000)
    ammonia_max: Optional[float] = Field(default=None, ge=0, le=1_000)
    nitrite_max: Optional[float] = Field(default=None, ge=0, le=1_000)
    thresholds: Optional[ThresholdsConfig] = None
    aiConfig: Optional[AIConfig] = None
    notifications: Optional[NotificationConfig] = None
