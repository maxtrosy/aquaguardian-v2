from pydantic import BaseModel, field_validator

from app.schemas.common import Email, NewPassword, Text


class LoginPayload(BaseModel):
    email: Email
    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("password is required")
        return value


class RegisterPayload(BaseModel):
    """El rol no se elige: quien se registra es dueno de sus propios estanques."""

    name: Text
    email: Email
    password: NewPassword


class TokenPasswordPayload(BaseModel):
    token: Text
    password: NewPassword


class ForgotPasswordPayload(BaseModel):
    email: Email


class ChangePasswordPayload(BaseModel):
    current_password: str
    new_password: NewPassword
