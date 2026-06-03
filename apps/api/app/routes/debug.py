from fastapi import APIRouter, Depends, HTTPException

from app.core.config import settings
from app.routes.deps import get_current_user_id
from app.services.demo_store import get_user_by_id, public_user, store_summary


router = APIRouter(tags=["Debug"])


@router.get("/debug/current-user", summary="Debug current user")
def current_user(user_id: str = Depends(get_current_user_id)):
    if settings.environment != "development":
        raise HTTPException(status_code=404, detail="Debug endpoints are only available in development")
    user = get_user_by_id(user_id)
    return {"user_id": user_id, "user": public_user(user) if user else None}


@router.get("/debug/store-summary", summary="Debug in-memory store summary")
def debug_store_summary(user_id: str = Depends(get_current_user_id)):
    if settings.environment != "development":
        raise HTTPException(status_code=404, detail="Debug endpoints are only available in development")
    return {
        "current_user_id": user_id,
        "users": store_summary(),
    }
