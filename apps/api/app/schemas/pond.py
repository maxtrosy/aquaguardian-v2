from typing import Literal, Optional

from pydantic import BaseModel

from app.schemas.common import NewId, OptionalText


PondState = Literal["active", "inactive", "normal", "warning", "critical"]


class PondCreate(BaseModel):
    pond_id: NewId
    name: OptionalText = None
    location: OptionalText = None
    status: Optional[PondState] = "active"


class PondUpdate(BaseModel):
    name: OptionalText = None
    location: OptionalText = None
    status: Optional[PondState] = None
