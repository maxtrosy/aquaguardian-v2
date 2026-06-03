from typing import Optional

from pydantic import BaseModel


class PondCreate(BaseModel):
    pond_id: str
    name: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = "active"


class PondUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
