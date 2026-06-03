from typing import Optional

from pydantic import BaseModel


class EdgeDevice(BaseModel):
    id: str
    device_id: str
    pond_id: str
    name: str
    status: str
    battery: int
    battery_percent: int
    is_online: bool
    device_kind: str = "water-quality-sensor"
    last_seen: str
    last_seen_at: str
