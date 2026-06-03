from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.repositories import alerts_repository, devices_repository, ponds_repository
from app.repositories.users_repository import get_user_by_id as db_get_user_by_id
from app.repositories.users_repository import public_user as db_public_user
from app.routes.deps import get_current_user_id
from app.services import data_service
from app.services.demo_store import get_user_by_id, public_user, store_summary


router = APIRouter(tags=["Debug"])


@router.get("/debug/current-user", summary="Debug current user")
def current_user(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if settings.environment != "development":
        raise HTTPException(status_code=404, detail="Debug endpoints are only available in development")
    if data_service.use_database(db):
        user = db_get_user_by_id(db, user_id)
        return {"storage": data_service.storage_name(), "user_id": user_id, "user": db_public_user(user) if user else None}
    user = get_user_by_id(user_id)
    return {"storage": data_service.storage_name(), "user_id": user_id, "user": public_user(user) if user else None}


@router.get("/debug/store-summary", summary="Debug in-memory store summary")
def debug_store_summary(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if settings.environment != "development":
        raise HTTPException(status_code=404, detail="Debug endpoints are only available in development")
    if data_service.use_database(db):
        return {
            "storage": data_service.storage_name(),
            "current_user_id": user_id,
            "users": db.query(User).count(),
            "ponds": len(ponds_repository.list_ponds_by_user(db, user_id)),
            "alerts": len(alerts_repository.list_alerts_by_user(db, user_id)),
            "devices": len(devices_repository.list_devices_by_user(db, user_id)),
        }
    return {
        "storage": data_service.storage_name(),
        "current_user_id": user_id,
        "users": store_summary(),
    }
