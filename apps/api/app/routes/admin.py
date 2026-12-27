from contextlib import contextmanager
from typing import Iterator, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_admin
from app.db.session import get_db
from app.routes.deps import CurrentUser
from app.schemas.admin import AdminUserCreate, AdminUserUpdate, PondAssignmentPayload
from app.services import admin_service


router = APIRouter(prefix="/admin", tags=["Admin"])


@contextmanager
def http_errors() -> Iterator[None]:
    """409 si la cuenta no admite el cambio; 503 si el correo no se pudo enviar."""
    try:
        yield
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


def found(result, detail: str = "User not found"):
    if not result:
        raise HTTPException(status_code=404, detail=detail)
    return result


@router.get("/users", summary="Admin: list users")
def list_users(current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    return admin_service.list_users(db)


@router.post("/users", summary="Admin: create invited user")
def create_user(
    payload: AdminUserCreate,
    current_user: CurrentUser = Depends(require_admin),
    db: Optional[Session] = Depends(get_db),
):
    with http_errors():
        return admin_service.create_user(db, current_user.id, payload)


@router.get("/users/{user_id}", summary="Admin: get user")
def get_user(user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)):
    return admin_service.user_response(db, found(admin_service.get_user(db, user_id)))


@router.patch("/users/{user_id}", summary="Admin: update user")
def update_user(
    user_id: str,
    payload: AdminUserUpdate,
    current_user: CurrentUser = Depends(require_admin),
    db: Optional[Session] = Depends(get_db),
):
    with http_errors():
        return found(admin_service.update_user(db, current_user.id, user_id, payload))


@router.delete("/users/{user_id}", summary="Admin: delete user")
def delete_user(
    user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)
):
    """Close the account for good. Its ponds, readings and audit history stay."""
    with http_errors():
        found(admin_service.close_user(db, current_user.id, user_id, "deleted"))
    return {"ok": True}


@router.post("/users/{user_id}/deactivate", summary="Admin: deactivate user")
def deactivate_user(
    user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)
):
    with http_errors():
        return found(admin_service.close_user(db, current_user.id, user_id, "disabled"))


@router.post("/users/{user_id}/activate", summary="Admin: activate user")
def activate_user(
    user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)
):
    with http_errors():
        return found(admin_service.activate_user(db, current_user.id, user_id))


@router.post("/users/{user_id}/resend-invite", summary="Admin: resend invitation")
def resend_invite(
    user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)
):
    with http_errors():
        return found(admin_service.send_link(db, current_user.id, user_id, "invite"))


@router.post("/users/{user_id}/force-password-reset", summary="Admin: force password reset")
def force_password_reset(
    user_id: str, current_user: CurrentUser = Depends(require_admin), db: Optional[Session] = Depends(get_db)
):
    with http_errors():
        return found(admin_service.send_link(db, current_user.id, user_id, "password_reset"))


@router.post("/users/{user_id}/pond-assignments", summary="Admin: assign pond")
def assign_pond(
    user_id: str,
    payload: PondAssignmentPayload,
    current_user: CurrentUser = Depends(require_admin),
    db: Optional[Session] = Depends(get_db),
):
    return found(admin_service.assign_pond(db, current_user.id, user_id, payload), "User or pond not found")


@router.delete("/users/{user_id}/pond-assignments/{pond_id}", summary="Admin: remove pond assignment")
def remove_assignment(
    user_id: str,
    pond_id: str,
    current_user: CurrentUser = Depends(require_admin),
    db: Optional[Session] = Depends(get_db),
):
    found(admin_service.remove_pond_assignment(db, current_user.id, user_id, pond_id), "Pond assignment not found")
    return {"ok": True}


@router.get("/audit", summary="Admin: list audit logs")
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    current_user: CurrentUser = Depends(require_admin),
    db: Optional[Session] = Depends(get_db),
):
    return admin_service.list_audit_logs(db, limit)
