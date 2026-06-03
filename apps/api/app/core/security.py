"""
security.py
-----------
Password hashing and JWT token utilities.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings


logger = logging.getLogger("app.core.security")

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

if settings.environment == "production" and settings.jwt_secret_key in (
    "change-me-in-production",
    "",
):
    logger.warning(
        "SECURITY WARNING: JWT_SECRET_KEY is using the default insecure value in production. "
        "Set a strong random value via Render environment variables."
    )


def hash_password(password: str) -> str:
    """Return a bcrypt hash of the given password."""
    return _pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """
    Verify a plain password against a stored hash.
    Supports bcrypt hashes and legacy plain:{password} format.
    """
    if password_hash.startswith("plain:"):
        return password_hash == f"plain:{plain_password}"
    try:
        return _pwd_context.verify(plain_password, password_hash)
    except Exception:
        return False


def create_access_token(
    subject: str,
    claims: Optional[Dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": "access",
        "iat": datetime.utcnow(),
        "exp": expire,
    }
    if claims:
        payload.update(claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and verify JWT. Returns payload dict or None."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != "access":
            return None
        return payload
    except JWTError as exc:
        logger.debug("JWT decode failed: %s", exc)
        return None


def mask_token(token: str) -> str:
    if not token or len(token) < 10:
        return "***"
    return f"{token[:6]}...{token[-4:]}"
