from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.permissions import require_write_access
from app.db.session import get_db
from app.routes.deps import get_current_user, CurrentUser
from app.schemas.settings import SettingsPayload
from app.services import data_service


router = APIRouter(tags=["Settings"])


# ── Global default settings ──────────────────────────────────────────────────

@router.get("/settings", summary="Get global default settings")
def get_global_settings(current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    return data_service.get_global_settings(current_user.id, db=db)


@router.put("/settings", summary="Update global default settings")
def update_global_settings(payload: SettingsPayload, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)):
    return data_service.update_global_settings(current_user.id, payload, db=db)


# ── Effective per-pond settings (global + override) ──────────────────────────

@router.get("/settings/ponds/{pond_id}", summary="Get effective settings for a pond")
def get_pond_effective_settings(pond_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.get_effective_settings(current_user.id, pond_id, db=db, is_admin=current_user.is_admin())


@router.put("/settings/ponds/{pond_id}", summary="Save pond-specific settings override")
def update_pond_override(pond_id: str, payload: SettingsPayload, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    data_service.update_pond_override(current_user.id, pond_id, payload, db=db, is_admin=current_user.is_admin())
    return data_service.get_effective_settings(current_user.id, pond_id, db=db, is_admin=current_user.is_admin())


# ── Legacy per-pond settings (kept for backward compatibility) ───────────────

@router.get("/settings/{pond_id}", summary="Get pond settings (legacy)")
def get_settings(pond_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.get_settings(current_user.id, pond_id, db=db, is_admin=current_user.is_admin())


@router.put("/settings/{pond_id}", summary="Update pond settings (legacy)")
def update_settings(pond_id: str, payload: SettingsPayload, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.update_settings(current_user.id, pond_id, payload, db=db, is_admin=current_user.is_admin())
