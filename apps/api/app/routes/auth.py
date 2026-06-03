from typing import Optional
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.repositories.users_repository import get_user_by_email, get_user_by_id, public_user as db_public_user
from app.routes.deps import get_current_user_id
from app.schemas.auth import ChangePasswordPayload, ForgotPasswordPayload, LoginPayload, TokenPasswordPayload
from app.services import admin_service, data_service
from app.services.demo_store import USERS, get_user_by_id as memory_get_user_by_id, public_user


router = APIRouter(tags=["Auth"])
logger = logging.getLogger("app.routes.auth")


def _make_auth_response(user_id: str, email: str, role: str, name: str) -> dict:
    token = create_access_token(
        subject=user_id,
        claims={"email": email, "role": role, "name": name},
    )
    return {
        "auth": {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        },
    }


@router.post("/auth/login", summary="Login")
def login(payload: LoginPayload, request: Request, db: Optional[Session] = Depends(get_db)):
    email = payload.email.strip().lower()
    ip = request.client.host if request.client else "unknown"

    if data_service.use_database(db):
        user = get_user_by_email(db, email)
        if user and verify_password(payload.password, user.password_hash):
            if not getattr(user, "is_active", True):
                logger.info("login blocked inactive email=%s ip=%s", email, ip)
                raise HTTPException(status_code=403, detail="Account is inactive")
            logger.info("login success email=%s user_id=%s ip=%s", email, user.id, ip)
            from app.repositories.users_repository import record_login
            record_login(db, user)
            auth = _make_auth_response(user.id, user.email, user.role, user.name)
            return {**auth, "user": db_public_user(user)}
        logger.info("login failed email=%s ip=%s", email, ip)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Memory mode
    user = USERS.get(email)
    if user and payload.password == user["password"]:
        logger.info("login success email=%s user_id=%s ip=%s storage=in-memory", email, user["id"], ip)
        auth = _make_auth_response(user["id"], user["email"], user["role"], user["name"])
        return {**auth, "user": public_user(user)}
    logger.info("login failed email=%s ip=%s storage=in-memory", email, ip)
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.get("/auth/me", summary="Get current user")
def me(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if data_service.use_database(db):
        user = get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return db_public_user(user)
    user = memory_get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return public_user(user)


@router.post("/auth/accept-invite", summary="Accept invitation")
def accept_invite(payload: TokenPasswordPayload, db: Optional[Session] = Depends(get_db)):
    if not admin_service.set_password_from_token(db, payload.token, "invite", payload.password):
        raise HTTPException(status_code=400, detail="Invalid or expired invitation token")
    return {"ok": True}


@router.post("/auth/forgot-password", summary="Request password reset")
def forgot_password(payload: ForgotPasswordPayload, db: Optional[Session] = Depends(get_db)):
    try:
        admin_service.forgot_password(db, payload.email)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return {"ok": True}


@router.post("/auth/reset-password", summary="Reset password")
def reset_password(payload: TokenPasswordPayload, db: Optional[Session] = Depends(get_db)):
    if not admin_service.set_password_from_token(db, payload.token, "password_reset", payload.password):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    return {"ok": True}


@router.post("/auth/change-password", summary="Change password")
def change_password(payload: ChangePasswordPayload, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if not admin_service.change_password(db, user_id, payload.current_password, payload.new_password):
        raise HTTPException(status_code=400, detail="Invalid current password")
    return {"ok": True}
