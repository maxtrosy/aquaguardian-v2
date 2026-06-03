from typing import Optional
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.users_repository import get_user_by_email, get_user_by_id, public_user as db_public_user, verify_demo_password
from app.routes.deps import get_current_user_id
from app.schemas.auth import LoginPayload
from app.services import data_service
from app.services.demo_store import USERS, get_user_by_id as memory_get_user_by_id, public_user


router = APIRouter(tags=["Auth"])
logger = logging.getLogger("app.routes.auth")


@router.post("/auth/login", summary="Demo login")
def login(payload: LoginPayload, request: Request, db: Optional[Session] = Depends(get_db)):
    email = payload.email.strip().lower()

    if data_service.use_database(db):
        user = get_user_by_email(db, email)
        if user and verify_demo_password(payload.password, user.password_hash):
            logger.info("login success email=%s user_id=%s ip=%s storage=database", email, user.id, request.client.host if request.client else "unknown")
            return {
                "auth": {"access_token": "dev-token-{0}".format(user.id), "token_type": "bearer"},
                "user": db_public_user(user),
            }
        logger.info("login failed email=%s ip=%s storage=database", email, request.client.host if request.client else "unknown")
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user = USERS.get(email)
    if user and payload.password == user["password"]:
        logger.info("login success email=%s user_id=%s ip=%s storage=in-memory", email, user["id"], request.client.host if request.client else "unknown")
        return {
            "auth": {"access_token": "dev-token-{0}".format(user["id"]), "token_type": "bearer"},
            "user": public_user(user),
        }
    logger.info("login failed email=%s ip=%s storage=in-memory", email, request.client.host if request.client else "unknown")
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.get("/auth/me", summary="Get current demo user")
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
