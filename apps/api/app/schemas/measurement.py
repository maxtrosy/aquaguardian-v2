from datetime import datetime, timedelta
from typing import Annotated, Any, Dict, List, Optional, Tuple

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, WithJsonSchema, field_validator, model_validator

from app.core import clock
from app.schemas.common import OptionalText, Text

# Un reloj adelantado mas que esto esta mal puesto.
CLOCK_TOLERANCE = timedelta(minutes=5)
# Lo que puede pasar una finca sin internet y todavia subir sus lecturas.
OLDEST_READING = timedelta(days=90)
MAX_BATCH = 500

MAIN = ("temperature", "ph", "oxygen", "turbidity")
# No son los rangos sanos: fuera de esto el valor no puede ser verdad.
POSSIBLE = {
    "temperature": (-5, 45), "ph": (0, 14), "oxygen": (0, 50), "dissolved_oxygen": (0, 50),
    "turbidity": (0, 10_000), "nitrite": (0, 1_000), "ammonia": (0, 1_000),
}


def _parameter(name: str, unit: str, **extra: Any) -> Any:
    low, high = POSSIBLE[name]
    return Field(ge=low, le=high, description=unit, **extra)


class _Reading(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    measured_at: Optional[AwareDatetime] = Field(
        default=None, description="When it was measured, with its time zone. Without it, now"
    )
    temperature: Optional[float] = _parameter("temperature", "°C", default=None)
    ph: Optional[float] = _parameter("ph", "pH", default=None)
    oxygen: Optional[float] = _parameter("oxygen", "mg/L", default=None)
    dissolved_oxygen: Optional[float] = _parameter("dissolved_oxygen", "Alias of oxygen", default=None)
    turbidity: Optional[float] = _parameter("turbidity", "NTU", default=None)
    nitrite: Optional[float] = _parameter("nitrite", "mg/L", default=None)
    ammonia: Optional[float] = _parameter("ammonia", "mg/L", default=None)
    battery_percent: Optional[int] = Field(default=None, ge=0, le=100)
    voltage: Optional[float] = Field(default=None, ge=0, le=60, description="Supply voltage of the sensor, V")
    signal_dbm: Optional[int] = Field(default=None, ge=-200, le=0, description="Radio signal, dBm")

    @field_validator("measured_at")
    @classmethod
    def validate_moment(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        moment, now = clock.to_naive_utc(value), clock.utc_now()
        if moment > now + CLOCK_TOLERANCE:
            raise ValueError("measured_at is in the future: check the clock of the sensor")
        if moment < now - OLDEST_READING:
            raise ValueError("measured_at is more than {0} days old".format(OLDEST_READING.days))
        return value

    @model_validator(mode="after")
    def validate_something_measured(self):
        if self._oxygen() is None and all(
            getattr(self, name) is None for name in ("temperature", "ph", "turbidity", "nitrite", "ammonia")
        ):
            raise ValueError("at least one parameter must be measured")
        return self

    def _oxygen(self) -> Optional[float]:
        return self.oxygen if self.oxygen is not None else self.dissolved_oxygen

    def moment(self) -> Optional[datetime]:
        return clock.to_naive_utc(self.measured_at) if self.measured_at else None

    def failed(self) -> Tuple[str, ...]:
        """Lo que se intento medir y no se pudo: viene en null. Lo que no se mide, no viene."""
        sent = self.model_fields_set | ({"oxygen"} if "dissolved_oxygen" in self.model_fields_set else set())
        return tuple(name for name in MAIN if name in sent and self.values()[name] is None)

    def values(self) -> Dict[str, Optional[float]]:
        oxygen = self._oxygen()
        return {
            "temperature": self.temperature, "ph": self.ph, "oxygen": oxygen, "dissolved_oxygen": oxygen,
            "turbidity": self.turbidity, "nitrite": self.nitrite, "ammonia": self.ammonia,
        }


class MeasurementCreate(_Reading):
    """Una lectura que escribe una persona. Los cuatro principales no se pueden olvidar, solo dejar en null."""

    pond_id: Text
    temperature: Optional[float] = _parameter("temperature", "°C. null if it could not be measured")
    ph: Optional[float] = _parameter("ph", "null if it could not be measured")
    turbidity: Optional[float] = _parameter("turbidity", "NTU. null if it could not be measured")
    device_id: OptionalText = Field(default=None, description="Sensor that sent the reading, to know it is alive")

    @model_validator(mode="after")
    def validate_oxygen(self):
        if not {"oxygen", "dissolved_oxygen"} & self.model_fields_set:
            raise ValueError("oxygen or dissolved_oxygen is required")
        return self


class SensorReading(_Reading):
    """Una lectura de un sensor. Un parametro sin su sonda no se manda; una sonda que fallo se manda en null."""

    @model_validator(mode="before")
    @classmethod
    def impossible_is_failed(cls, data: Any) -> Any:
        """Un valor imposible es una sonda danada, y no es razon para perder lo que midieron las demas."""
        if not isinstance(data, dict):
            return data
        return {
            name: None if name in POSSIBLE and _is_impossible(value, *POSSIBLE[name]) else value
            for name, value in data.items()
        }


def _is_impossible(value: Any, low: float, high: float) -> bool:
    # Un NaN no cumple ninguna comparacion: tambien cuenta como imposible.
    return isinstance(value, (int, float)) and not low <= value <= high


class SensorUpload(BaseModel):
    """Las lecturas se validan de a una: una mala no bloquea las demas de la cola."""

    readings: List[Annotated[Dict[str, Any], WithJsonSchema(SensorReading.model_json_schema())]] = Field(
        min_length=1, max_length=MAX_BATCH
    )
