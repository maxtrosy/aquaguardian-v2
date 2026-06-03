"""
deps.py
-------
FastAPI dependencies for authentication.

Resolution order for Authorization: Bearer <token>:
  1. Try to decode as a JWT access token → extract sub, role, is_active.
  2. If ALLOW_DEMO_LOGIN=true, fall back to legacy demo token lookup.
  3. If no Authorization header, fall back to DEFAULT_USER_ID (demo mode).
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from fastapi import Header, HTTPException

from app.core.config import settings
from app.core.security import decode_access_token
from app.services.demo_store import DEFAULT_USER_ID, TOKEN_TO_USER_ID, USERS


logger = logging.getLogger("app.routes.deps")

# Role constants
ROLE_ADMIN = "admin"
ROLE_OWNER = "owner"
ROLE_TECHNICIAN = "technician"
ROLE_VIEWER = "viewer"

# Roles that can write data
WRITE_ROLES = {ROLE_ADMIN, ROLE_OWNER, ROLE_TECHNICIAN}
# Roles that can only read
READ_ONLY_ROLES = {ROLE_VIEWER}


@dataclass
class CurrentUser:
    id: str
    role: str = "viewer"
    is_active: bool = True
    name: str = ""
    email: str = ""

    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    def can_write(self) -> bool:
        return self.role in WRITE_ROLES

    def check_active(self) -> None:
        """Raise 403 if user is inactive."""
        if not self.is_active:
            raise HTTPException(status_code=403, detail="Account is inactive")


# ── Demo user lookup (memory mode) ───────────────────────────────────────────

_DEMO_USER_BY_ID = {u["id"]: u for u in USERS.values()}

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


# ── Primary dependency ────────────────────────────────────────────────────────

def get_current_user(authorization: str = Header(default="")) -> CurrentUser:
    """
    Extract and validate the current user from the Authorization header.
    Returns a CurrentUser with id, role, is_active.
    Falls back to DEFAULT_USER_ID (demo-admin) when no token is provided.
    """
    if not authorization:
        return _demo_user_to_current(DEFAULT_USER_ID)

    token = authorization
    if token.lower().startswith("bearer "):
        token = token[7:].strip()

    if not token:
        return _demo_user_to_current(DEFAULT_USER_ID)

    # 1. Try JWT
    payload = decode_access_token(token)
    if payload:
        user_id = payload.get("sub", "")
        if user_id:
            user = CurrentUser(
                id=user_id,
                role=payload.get("role", ROLE_VIEWER),
                name=payload.get("name", ""),
                email=payload.get("email", ""),
                is_active=True,  # Trust the token; DB check happens in route if needed
            )
            return user

    # 2. Legacy demo tokens (if enabled)
    if settings.allow_demo_login:
        legacy_id = TOKEN_TO_USER_ID.get(token)
        if legacy_id:
            logger.debug("Legacy demo token used for user %s", legacy_id)
            return _demo_user_to_current(legacy_id)

    # 3. Unknown token — fall back to default (demo behaviour)
    logger.debug("Unrecognised token, falling back to default user")
    return _demo_user_to_current(DEFAULT_USER_ID)


def get_current_user_id(authorization: str = Header(default="")) -> str:
    """Backward-compatible dependency returning just the user_id string."""
    return get_current_user(authorization).id
