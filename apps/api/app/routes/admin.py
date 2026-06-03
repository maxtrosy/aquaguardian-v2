from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_admin
from app.db.session import get_db
from app.routes.deps import CurrentUser
from app.schemas.admin import AdminUserCreate, AdminUserUpdate, PondAssignmentPayload
from app.services import admin_service


router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", summary="Admin: list users")
def list_users(current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    return admin_service.list_users(db)


@router.post("/users", summary="Admin: create invited user")
def create_user(payload: AdminUserCreate, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    try:
        return admin_service.create_user(db, current_user.id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.get("/users/{user_id}", summary="Admin: get user")
def get_user(user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    user = admin_service.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return admin_service.user_response(db, user)


@router.patch("/users/{user_id}", summary="Admin: update user")
def update_user(user_id: str, payload: AdminUserUpdate, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    user = admin_service.update_user(db, current_user.id, user_id, payload)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.delete("/users/{user_id}", summary="Admin: delete user")
def delete_user(user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    try:
        ok = admin_service.delete_user(db, current_user.id, user_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    if not ok:
        raise HTTPException(status_code=404, detail="User not found")
    return {"ok": True}


@router.post("/users/{user_id}/deactivate", summary="Admin: deactivate user")
def deactivate_user(user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    try:
        user = admin_service.set_user_active(db, current_user.id, user_id, False)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/users/{user_id}/activate", summary="Admin: activate user")
def activate_user(user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    user = admin_service.set_user_active(db, current_user.id, user_id, True)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/users/{user_id}/resend-invite", summary="Admin: resend invitation")
def resend_invite(user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    try:
        result = admin_service.create_token_for_user(db, current_user.id, user_id, "invite")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return result


@router.post("/users/{user_id}/force-password-reset", summary="Admin: force password reset")
def force_password_reset(user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    try:
        result = admin_service.create_token_for_user(db, current_user.id, user_id, "password_reset")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return result


@router.post("/users/{user_id}/pond-assignments", summary="Admin: assign pond")
def assign_pond(user_id: str, payload: PondAssignmentPayload, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    result = admin_service.assign_pond(db, current_user.id, user_id, payload)
    if not result:
        raise HTTPException(status_code=404, detail="User or pond not found")
    return result


@router.delete("/users/{user_id}/pond-assignments/{pond_id}", summary="Admin: remove pond assignment")
def remove_assignment(user_id: str, pond_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    if not admin_service.remove_pond_assignment(db, current_user.id, user_id, pond_id):
        raise HTTPException(status_code=404, detail="Pond assignment not found")
    return {"ok": True}


@router.get("/audit", summary="Admin: list audit logs")
def list_audit_logs(limit: int = Query(default=100, ge=1, le=500), current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    return admin_service.list_audit_logs(db, limit)
