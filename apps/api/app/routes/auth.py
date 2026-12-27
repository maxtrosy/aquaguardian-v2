from typing import Optional
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core import rate_limit
from app.core.config import settings
from app.core.logging import mask_email
from app.core.security import create_access_token
from app.db.session import get_db
from app.repositories.users_repository import public_user as db_public_user
from app.routes.deps import get_current_user_id
from app.schemas.auth import (
    ChangePasswordPayload, ForgotPasswordPayload, LoginPayload, RegisterPayload, TokenPasswordPayload,
)
from app.services import admin_service, data_service, email_service
from app.services.demo_store import public_user


router = APIRouter(tags=["Auth"])
logger = logging.getLogger("app.routes.auth")


def _session_for(user: dict) -> dict:
    claims = {"email": user["email"], "role": user["role"], "name": user["name"]}
    return {
        "access_token": create_access_token(subject=user["id"], claims=claims),
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
    }


@router.post("/auth/login", summary="Login")
def login(payload: LoginPayload, request: Request, db: Optional[Session] = Depends(get_db)):
    """Too many failed attempts answer 429, even with the right password, until Retry-After passes."""
    email, ip = payload.email, rate_limit.client_ip(request)
    limits = ((rate_limit.login_by_client, f"{ip}|{email}"), (rate_limit.login_by_account, email))
    for limiter, key in limits:
        limiter.check(key)
    try:
        user = admin_service.authenticate(db, email, payload.password)
    except PermissionError as exc:
        logger.info("login blocked inactive email=%s ip=%s", mask_email(email), ip)
        raise HTTPException(status_code=403, detail=str(exc))
    if user is None:
        for limiter, key in limits:
            limiter.hit(key)
        logger.info("login failed email=%s ip=%s", mask_email(email), ip)
        raise HTTPException(status_code=401, detail="Invalid credentials")
    for limiter, key in limits:
        limiter.clear(key)
    logger.info("login success user_id=%s ip=%s", user["id"], ip)
    return {"auth": _session_for(user), "user": user}


@router.post("/auth/register", status_code=201, summary="Create an account")
def register(payload: RegisterPayload, request: Request, db: Optional[Session] = Depends(get_db)):
    """The new account is always an owner: it only sees the ponds it creates or gets assigned."""
    if not settings.allow_self_registration:
        raise HTTPException(status_code=403, detail="Self registration is disabled")
    rate_limit.registration_by_client.spend(rate_limit.client_ip(request))
    try:
        user = admin_service.register(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"auth": _session_for(user), "user": user}


@router.get("/auth/me", summary="Get current user")
def me(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    user = admin_service.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return db_public_user(user) if data_service.use_database(db) else public_user(user)


@router.post("/auth/accept-invite", summary="Accept invitation")
def accept_invite(payload: TokenPasswordPayload, db: Optional[Session] = Depends(get_db)):
    if not admin_service.set_password_from_token(db, payload.token, "invite", payload.password):
        raise HTTPException(status_code=400, detail="Invalid or expired invitation token")
    return {"ok": True}


@router.post("/auth/forgot-password", summary="Request password reset")
def forgot_password(
    payload: ForgotPasswordPayload,
    request: Request,
    background: BackgroundTasks,
    db: Optional[Session] = Depends(get_db),
):
    """Always answers the same, so nobody can use it to find out which emails have an account."""
    rate_limit.reset_by_client.spend(rate_limit.client_ip(request))
    message = admin_service.forgot_password(db, payload.email)
    if message:
        background.add_task(email_service.deliver, email_service.send_password_reset_email, *message)
    return {"ok": True}


@router.post("/auth/reset-password", summary="Reset password")
def reset_password(payload: TokenPasswordPayload, db: Optional[Session] = Depends(get_db)):
    if not admin_service.set_password_from_token(db, payload.token, "password_reset", payload.password):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    return {"ok": True}


@router.post("/auth/change-password", summary="Change password")
def change_password(
    payload: ChangePasswordPayload,
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
    """Closes every other session. The response brings a new one for the person who changed it."""
    key = f"change|{user_id}"
    rate_limit.login_by_client.check(key)
    user = admin_service.change_password(db, user_id, payload.current_password, payload.new_password)
    if not user:
        rate_limit.login_by_client.hit(key)
        raise HTTPException(status_code=400, detail="Invalid current password")
    rate_limit.login_by_client.clear(key)
    return {"ok": True, "auth": _session_for(user)}
