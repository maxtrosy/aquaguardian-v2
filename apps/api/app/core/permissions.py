"""
permissions.py
--------------
Role-based access control helpers for AquaGuardian.

Roles (in order of access level):
  admin      — full access to everything
  owner      — own ponds + measurements + alerts + settings
  technician — assigned ponds (read + technical write)
  viewer     — assigned ponds (read only)
"""

from typing import Optional
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.routes.deps import CurrentUser, get_current_user, ROLE_ADMIN
from app.services import data_service


# ── Role guards (FastAPI dependencies) ───────────────────────────────────────

def require_authenticated(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Block inactive users. Allow any valid/fallback user."""
    current_user.check_active()
    return current_user


def require_admin(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Allow admin only. Raises 403 for other roles."""
    current_user.check_active()
    if not current_user.is_admin():
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


def require_write_access(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Block viewer role from write operations. Raises 403."""
    current_user.check_active()
    if not current_user.can_write():
        raise HTTPException(status_code=403, detail="Write access not allowed for this role")
    return current_user


# ── Pond access check ─────────────────────────────────────────────────────────

def require_pond(
    user: CurrentUser, pond_id: str, db: Optional[Session], write: bool = False
) -> data_service.PondAccess:
    """404 si la persona no puede ver el estanque; 403 si solo lo puede ver y quiere cambiarlo."""
    access = data_service.pond_access(user.id, pond_id, db=db, is_admin=user.is_admin())
    if access is None:
        raise HTTPException(status_code=404, detail="Pond not found")
    if write and not access.can_write:
        raise HTTPException(status_code=403, detail="You only have read access to this pond")
    return access


def can_access_pond(
    user: CurrentUser,
    pond_owner_id: str,
    pond_id: Optional[str] = None,
    db: Optional[Session] = None,
) -> bool:
    """
    Return True if the user can access the given pond.

    Rules:
      - admin → always True
      - owner/technician/viewer → must be the pond owner OR have an assignment

    In DB mode, assignment lookup uses pond_assignments_repository.
    In memory mode (tests), ownership check only.
    """
    if user.is_admin():
        return True

    # Ownership check (current primary model)
    if user.id == pond_owner_id:
        return True

    # Assignment check (DB mode only)
    if db is not None and pond_id is not None:
        try:
            from app.repositories.pond_assignments_repository import has_assignment
            return has_assignment(db, user.id, pond_id)
        except Exception:
            pass

    return False


def assert_pond_access(
    user: CurrentUser,
    pond_owner_id: str,
    pond_id: Optional[str] = None,
    db: Optional[Session] = None,
) -> None:
    """Raise 403 if the user cannot access the given pond."""
    if not can_access_pond(user, pond_owner_id, pond_id=pond_id, db=db):
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this pond",
        )


# ── Helpers ───────────────────────────────────────────────────────────────────

def is_admin(role: str) -> bool:
    return role == ROLE_ADMIN
