from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.routes.deps import get_current_user_id
from app.schemas.settings import SettingsPayload
from app.services import data_service


router = APIRouter(tags=["Settings"])


@router.get("/settings/{pond_id}", summary="Get pond settings")
def get_settings(pond_id: str, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(user_id, pond_id, db=db):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.get_settings(user_id, pond_id, db=db)


@router.put("/settings/{pond_id}", summary="Update pond settings")
def update_settings(pond_id: str, payload: SettingsPayload, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(user_id, pond_id, db=db):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.update_settings(user_id, pond_id, payload, db=db)
