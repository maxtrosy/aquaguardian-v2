from typing import Optional

from pydantic import BaseModel
from pydantic import Field
from pydantic import field_validator


class MeasurementCreate(BaseModel):
    pond_id: str
    temperature: float = Field(ge=-5, le=45)
    ph: float = Field(ge=0, le=14)
    oxygen: Optional[float] = None
    dissolved_oxygen: Optional[float] = None
    turbidity: float = Field(ge=0)
    nitrite: Optional[float] = Field(default=0.0, ge=0)
    ammonia: Optional[float] = Field(default=0.0, ge=0)

    @field_validator("pond_id")
    @classmethod
    def validate_pond_id(cls, value: str) -> str:
        pond_id = value.strip()
        if not pond_id:
            raise ValueError("pond_id is required")
        return pond_id

    @field_validator("oxygen", "dissolved_oxygen")
    @classmethod
    def validate_optional_non_negative(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and value < 0:
            raise ValueError("value must be greater than or equal to 0")
        return value
