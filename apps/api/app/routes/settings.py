from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.permissions import require_write_access
from app.db.session import get_db
from app.routes.deps import get_current_user, CurrentUser
from app.schemas.settings import SettingsPayload
from app.services import data_service


router = APIRouter(tags=["Settings"])


@router.get("/settings/{pond_id}", summary="Get pond settings")
def get_settings(pond_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.get_settings(current_user.id, pond_id, db=db, is_admin=current_user.is_admin())


@router.put("/settings/{pond_id}", summary="Update pond settings")
def update_settings(pond_id: str, payload: SettingsPayload, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.update_settings(current_user.id, pond_id, payload, db=db, is_admin=current_user.is_admin())
