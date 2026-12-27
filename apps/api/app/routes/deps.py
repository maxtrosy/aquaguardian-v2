"""
FastAPI dependencies for authentication.

A valid token says who the person is; the stored account decides whether they
can still get in and with which role. Without a token, only a local in-memory
API lets you in (as the demo admin), so the demo works without setup.
"""

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token, issued_before
from app.db.session import get_db
from app.repositories.users_repository import get_user_by_id
from app.services.demo_store import DEFAULT_USER_ID, TOKEN_TO_USER_ID, get_user_by_id as get_memory_user


logger = logging.getLogger("app.routes.deps")

ROLE_ADMIN = "admin"
ROLE_OWNER = "owner"
ROLE_TECHNICIAN = "technician"
ROLE_VIEWER = "viewer"

WRITE_ROLES = {ROLE_ADMIN, ROLE_OWNER, ROLE_TECHNICIAN}
READ_ONLY_ROLES = {ROLE_VIEWER}


@dataclass
class CurrentUser:
    id: str
    role: str = ROLE_VIEWER
    is_active: bool = True
    name: str = ""
    email: str = ""

    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def can_write(self) -> bool:
        return self.role in WRITE_ROLES

    def check_active(self) -> None:
        if not self.is_active:
            raise HTTPException(status_code=403, detail="Account is inactive")


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def _demo_user(user_id: str) -> CurrentUser:
    user = get_memory_user(user_id)
    return CurrentUser(id=user_id, role=user["role"], name=user["name"], email=user["email"])


def _from_database(db: Session, payload: Dict[str, Any]) -> CurrentUser:
    user = get_user_by_id(db, payload["sub"])
    if user is None or not user.is_active:
        raise _unauthorized("Account is inactive")
    if issued_before(payload, user.password_changed_at):
        raise _unauthorized("Session expired")
    return CurrentUser(id=user.id, role=user.role, name=user.name, email=user.email)


def _from_memory(payload: Dict[str, Any]) -> CurrentUser:
    user = get_memory_user(payload["sub"]) or {}
    if not user.get("is_active", True):
        raise _unauthorized("Account is inactive")
    if issued_before(payload, user.get("password_changed_at")):
        raise _unauthorized("Session expired")
    return CurrentUser(
        id=payload["sub"],
        role=payload.get("role", ROLE_VIEWER),
        name=payload.get("name", ""),
        email=payload.get("email", ""),
    )


# Le dice a /docs que estas rutas llevan token, para que muestre el boton Authorize.
_documented_bearer = HTTPBearer(auto_error=False, description="El access_token que devuelve /auth/login.")


def get_current_user(
    authorization: str = Header(default="", include_in_schema=False),
    db: Optional[Session] = Depends(get_db),
    _documented: Any = Depends(_documented_bearer),
) -> CurrentUser:
    token = authorization.strip()
    if token[:7].lower() == "bearer ":
        token = token[7:].strip()

    payload = decode_access_token(token) if token else None
    if payload and payload.get("sub"):
        if settings.database_enabled and db is not None:
            return _from_database(db, payload)
        return _from_memory(payload)

    if settings.is_local and not settings.database_enabled:
        legacy_id = TOKEN_TO_USER_ID.get(token) if settings.allow_demo_login else None
        return _demo_user(legacy_id or DEFAULT_USER_ID)

    raise _unauthorized("Invalid authorization token" if token else "Missing authorization token")


def get_current_user_id(current_user: CurrentUser = Depends(get_current_user)) -> str:
    return current_user.id
