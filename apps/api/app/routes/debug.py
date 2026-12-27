"""Solo se publica fuera de produccion (ver main.py)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.repositories.users_repository import public_user as db_public_user
from app.routes.deps import CurrentUser, get_current_user
from app.services import admin_service, data_service
from app.services.demo_store import public_user, store_summary


def only_local() -> None:
    if not settings.is_local:
        raise HTTPException(status_code=404, detail="Debug endpoints are only available in development")


router = APIRouter(tags=["Debug"], dependencies=[Depends(only_local)])


@router.get("/debug/current-user", summary="Debug current user")
def current_user(current: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    user = admin_service.get_user(db, current.id)
    show = db_public_user if data_service.use_database(db) else public_user
    return {"storage": data_service.storage_name(), "user_id": current.id, "user": show(user) if user else None}


@router.get("/debug/store-summary", summary="Debug storage summary")
def debug_store_summary(current: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    summary = {"storage": data_service.storage_name(), "current_user_id": current.id}
    if not data_service.use_database(db):
        return {**summary, "users": store_summary()}
    is_admin = current.is_admin()
    return {
        **summary,
        "users": db.query(User).count(),
        "ponds": len(data_service.list_ponds(current.id, db=db, is_admin=is_admin)),
        "alerts": len(data_service.list_alerts(current.id, db=db, is_admin=is_admin)),
        "devices": len(sensor_service.list_devices(current.id, db=db, is_admin=is_admin)),
    }
