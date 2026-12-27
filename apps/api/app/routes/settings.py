from contextlib import contextmanager
from typing import Iterator, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.permissions import require_pond, require_write_access
from app.db.session import get_db
from app.routes.deps import CurrentUser, get_current_user
from app.schemas.settings import SettingsPayload
from app.services import data_service


router = APIRouter(tags=["Settings"])


@contextmanager
def valid_ranges() -> Iterator[None]:
    try:
        yield
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


# ── Global default settings ──────────────────────────────────────────────────

@router.get("/settings", summary="Get global default settings")
def get_global_settings(
    current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)
):
    return data_service.get_general_settings(current_user.id, db=db)


@router.put("/settings", summary="Update global default settings")
def update_global_settings(
    payload: SettingsPayload,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    with valid_ranges():
        return data_service.update_general_settings(current_user.id, payload, db=db)


# ── Effective per-pond settings (global + override) ──────────────────────────
# Siempre son las del dueno del estanque: con esas se analiza cada lectura.

@router.get("/settings/ponds/{pond_id}", summary="Get effective settings for a pond")
def get_pond_effective_settings(
    pond_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)
):
    return data_service.get_pond_settings(require_pond(current_user, pond_id, db).owner_id, pond_id, db=db)


@router.put("/settings/ponds/{pond_id}", summary="Save pond-specific settings override")
def update_pond_override(
    pond_id: str,
    payload: SettingsPayload,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    owner_id = require_pond(current_user, pond_id, db, write=True).owner_id
    with valid_ranges():
        return data_service.update_pond_settings(owner_id, pond_id, payload, db=db)


@router.delete("/settings/ponds/{pond_id}", summary="Remove the override and go back to the global settings")
def delete_pond_override(
    pond_id: str, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)
):
    owner_id = require_pond(current_user, pond_id, db, write=True).owner_id
    return data_service.remove_pond_settings(owner_id, pond_id, db=db)


# ── Legacy per-pond settings (kept for backward compatibility) ───────────────

@router.get("/settings/{pond_id}", summary="Get pond settings (legacy)")
def get_settings(
    pond_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)
):
    return {**get_pond_effective_settings(pond_id, current_user, db)["effective"], "pond_id": pond_id}


@router.put("/settings/{pond_id}", summary="Update pond settings (legacy)")
def update_settings(
    pond_id: str,
    payload: SettingsPayload,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    return update_pond_override(pond_id, payload, current_user, db)["effective"]
