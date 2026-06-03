from typing import Optional

from pydantic import BaseModel
from pydantic import field_validator


def _clean_required(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("{0} is required".format(field_name))
    return cleaned


def _clean_optional(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("value cannot be empty")
    return cleaned


class PondCreate(BaseModel):
    pond_id: str
    name: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = "active"

    @field_validator("pond_id")
    @classmethod
    def validate_pond_id(cls, value: str) -> str:
        return _clean_required(value, "pond_id")

    @field_validator("name", "location", "status")
    @classmethod
    def validate_optional_text(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional(value)


class PondUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None

    @field_validator("name", "location", "status")
    @classmethod
    def validate_optional_text(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional(value)
