from typing import Optional

from pydantic import BaseModel


class MeasurementCreate(BaseModel):
    pond_id: str
    temperature: float
    ph: float
    oxygen: Optional[float] = None
    dissolved_oxygen: Optional[float] = None
    turbidity: float
    nitrite: Optional[float] = 0.0
    ammonia: Optional[float] = 0.0
