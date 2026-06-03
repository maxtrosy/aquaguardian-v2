from typing import Optional

from pydantic import BaseModel, field_validator


VALID_ROLES = {"admin", "owner", "technician", "viewer"}


class AdminUserCreate(BaseModel):
    email: str
    name: str
    role: str = "viewer"

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or "." not in email:
            raise ValueError("email must be valid")
        return email

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("name is required")
        return name

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        role = value.strip().lower()
        if role not in VALID_ROLES:
            raise ValueError("role is invalid")
        return role


class AdminUserUpdate(BaseModel):
    email: Optional[str] = None
    name: Optional[str] = None
    role: Optional[str] = None
    invite_status: Optional[str] = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        email = value.strip().lower()
        if "@" not in email or "." not in email:
            raise ValueError("email must be valid")
        return email

    @field_validator("name", "invite_status")
    @classmethod
    def validate_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("value cannot be empty")
        return cleaned

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        role = value.strip().lower()
        if role not in VALID_ROLES:
            raise ValueError("role is invalid")
        return role


class PondAssignmentPayload(BaseModel):
    pond_id: str
    role: str = "technician"

    @field_validator("pond_id", "role")
    @classmethod
    def validate_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("value is required")
        return cleaned


class AdminUserPondAssignment(BaseModel):
    pond_id: str
    pond_name: Optional[str] = None


class AdminUserEffectivePond(BaseModel):
    pond_id: str
    pond_name: Optional[str] = None
    access_source: str


class AdminUserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    is_active: bool
    invite_status: str
    last_login_at: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    pond_assignments: list[AdminUserPondAssignment] = []
    effective_ponds: list[AdminUserEffectivePond] = []
