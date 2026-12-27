"""
security.py
-----------
Password hashing and JWT token utilities.
"""

import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Any, Dict, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core import clock
from app.core.config import settings


logger = logging.getLogger("app.core.security")

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# bcrypt solo mira los primeros 72 bytes: lo que sobra no protege nada.
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72

# Las invitaciones viejas se guardaron con esta clave fija. No puede abrir ninguna cuenta.
_LEGACY_INVITE_PASSWORD = "pending-invite"
_UNUSABLE_PREFIX = "!"


def hash_password(password: str) -> str:
    """Return a bcrypt hash of the given password."""
    return _pwd_context.hash(password)


def unusable_password() -> str:
    """Valor para cuentas que todavia no tienen contrasena: ninguna clave lo cumple."""
    return _UNUSABLE_PREFIX + secrets.token_hex(16)


def _matches(plain_password: str, password_hash: str) -> bool:
    if password_hash.startswith("plain:"):
        return hmac.compare_digest(password_hash.encode(), f"plain:{plain_password}".encode())
    try:
        return _pwd_context.verify(plain_password, password_hash)
    except Exception:
        return False


def verify_password(plain_password: str, password_hash: str) -> bool:
    """
    Verify a plain password against a stored hash.
    Supports bcrypt hashes and legacy plain:{password} format.
    """
    if plain_password == _LEGACY_INVITE_PASSWORD or password_hash.startswith(_UNUSABLE_PREFIX):
        return False
    return _matches(plain_password, password_hash)


def has_usable_password(password_hash: Optional[str]) -> bool:
    if not password_hash or password_hash.startswith(_UNUSABLE_PREFIX):
        return False
    return not _matches(_LEGACY_INVITE_PASSWORD, password_hash)


@lru_cache(maxsize=1)
def _decoy_hash() -> str:
    return hash_password(secrets.token_hex(16))


def waste_verification_time(plain_password: str) -> None:
    """Gasta lo mismo que una verificacion real, para que el tiempo no diga si el correo existe."""
    _matches(plain_password, _decoy_hash())


def create_access_token(
    subject: str,
    claims: Optional[Dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    now = clock.utc_now()
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": "access",
        "iat": now,
        "exp": now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes)),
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


def issued_before(payload: Dict[str, Any], moment: Optional[datetime]) -> bool:
    """True si la sesion es anterior a `moment` (por ejemplo, al ultimo cambio de contrasena)."""
    if moment is None:
        return False
    issued = datetime(1970, 1, 1) + timedelta(seconds=int(payload.get("iat", 0)))
    return issued < moment.replace(microsecond=0)


DEVICE_KEY_PREFIX = "agd_"


def new_device_key() -> str:
    return DEVICE_KEY_PREFIX + secrets.token_urlsafe(32)


def device_key_hash(key: str) -> str:
    """La clave es aleatoria y larga: no necesita un hash lento como las contrasenas."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def mask_token(token: str) -> str:
    if not token or len(token) < 10:
        return "***"
    return f"{token[:6]}...{token[-4:]}"
