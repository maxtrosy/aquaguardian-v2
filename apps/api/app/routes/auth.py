from fastapi import APIRouter, Depends, HTTPException

from app.routes.deps import get_current_user_id
from app.schemas.auth import LoginPayload
from app.services.demo_store import USERS, get_user_by_id, public_user


router = APIRouter(tags=["Auth"])


@router.post("/auth/login", summary="Demo login")
def login(payload: LoginPayload):
    email = payload.email.strip().lower()
    user = USERS.get(email)
    if user and payload.password == user["password"]:
        return {
            "auth": {
                "access_token": "dev-token-{0}".format(user["id"]),
                "token_type": "bearer",
            },
            "user": public_user(user),
        }
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.get("/auth/me", summary="Get current demo user")
def me(user_id: str = Depends(get_current_user_id)):
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return public_user(user)
