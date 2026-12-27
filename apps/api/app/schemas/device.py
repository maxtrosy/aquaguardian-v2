from pydantic import BaseModel

from app.schemas.common import NewId, OptionalText, Text


class DeviceCreate(BaseModel):
    device_id: NewId
    pond_id: Text
    name: OptionalText = None


class DeviceUpdate(BaseModel):
    pond_id: OptionalText = None
    name: OptionalText = None
