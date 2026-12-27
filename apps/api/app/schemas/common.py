"""Validaciones que comparten varios formularios."""

import re
from typing import Annotated, Optional

from pydantic import AfterValidator

from app.core.security import MAX_PASSWORD_BYTES, MIN_PASSWORD_LENGTH


VALID_ROLES = {"admin", "owner", "technician", "viewer"}

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def _email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 254 or not _EMAIL.fullmatch(email):
        raise ValueError("email must be valid")
    return email


def _text(value: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError("value cannot be empty")
    if len(cleaned) > 120:
        raise ValueError("value must have at most 120 characters")
    return cleaned


def _role(value: str) -> str:
    role = value.strip().lower()
    if role not in VALID_ROLES:
        raise ValueError("role is invalid")
    return role


def _new_password(value: str) -> str:
    # No se recorta: los espacios tambien son parte de la contrasena.
    if not value.strip() or len(value) < MIN_PASSWORD_LENGTH:
        raise ValueError("password must have at least {0} characters".format(MIN_PASSWORD_LENGTH))
    if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("password must have at most {0} bytes".format(MAX_PASSWORD_BYTES))
    return value


def _new_id(value: str) -> str:
    """El ID viaja en la direccion, y "__global__" esta reservado."""
    new_id = value.strip()
    if not _ID.fullmatch(new_id):
        raise ValueError("the ID can only have letters, numbers, dots and dashes")
    return new_id


Email = Annotated[str, AfterValidator(_email)]
Text = Annotated[str, AfterValidator(_text)]
OptionalText = Optional[Text]
Role = Annotated[str, AfterValidator(_role)]
NewPassword = Annotated[str, AfterValidator(_new_password)]
NewId = Annotated[str, AfterValidator(_new_id)]
