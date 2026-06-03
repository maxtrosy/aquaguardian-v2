from fastapi import Header

from app.services.demo_store import DEFAULT_USER_ID, get_user_id_from_token


def get_current_user_id(authorization: str = Header(default="")) -> str:
    if not authorization:
        return DEFAULT_USER_ID
    return get_user_id_from_token(authorization) or DEFAULT_USER_ID
