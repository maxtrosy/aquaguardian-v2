"""
FastAPI dependencies for authentication.

Production never falls back to the demo admin user. The dev-admin fallback is
kept only for local/demo developer ergonomics outside production.
"""

import logging
from dataclasses import dataclass

from fastapi import Header, HTTPException

from app.core.config import settings
from app.core.security import decode_access_token
from app.services.demo_store import DEFAULT_USER_ID, TOKEN_TO_USER_ID, USERS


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


_DEMO_USER_BY_ID = {user["id"]: user for user in USERS.values()}


def _is_production() -> bool:
    return settings.environment == "production"


def _demo_user_to_current(user_id: str) -> CurrentUser:
    user = _DEMO_USER_BY_ID.get(user_id)
    if user:
        return CurrentUser(
            id=user["id"],
            role=user.get("role", ROLE_VIEWER),
            name=user.get("name", ""),
            email=user.get("email", ""),
            is_active=True,
        )
    return CurrentUser(id=user_id, role=ROLE_VIEWER)


def _development_fallback() -> CurrentUser:
    return _demo_user_to_current(DEFAULT_USER_ID)


def get_current_user(authorization: str = Header(default="")) -> CurrentUser:
    if not authorization:
        if _is_production():
            raise HTTPException(status_code=401, detail="Missing authorization token")
        return _development_fallback()

    token = authorization
    if token.lower().startswith("bearer "):
        token = token[7:].strip()

    if not token:
        if _is_production():
            raise HTTPException(status_code=401, detail="Missing authorization token")
        return _development_fallback()

    payload = decode_access_token(token)
    if payload:
        user_id = payload.get("sub", "")
        if user_id:
            return CurrentUser(
                id=user_id,
                role=payload.get("role", ROLE_VIEWER),
                name=payload.get("name", ""),
                email=payload.get("email", ""),
                is_active=True,
            )

    if settings.allow_demo_login and not _is_production():
        legacy_id = TOKEN_TO_USER_ID.get(token)
        if legacy_id:
            logger.debug("Legacy demo token used for user %s", legacy_id)
            return _demo_user_to_current(legacy_id)

    if _is_production():
        raise HTTPException(status_code=401, detail="Invalid authorization token")

    logger.debug("Unrecognised token, falling back to default user")
    return _development_fallback()


def get_current_user_id(authorization: str = Header(default="")) -> str:
    return get_current_user(authorization).id
