from datetime import timedelta
from typing import Optional
import hashlib
import secrets

from sqlalchemy.orm import Session

from app.core import clock
from app.models.user_token import UserToken


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user_token(db: Session, user_id: str, token_type: str, expires_in_hours: int = 48) -> str:
    raw_token = secrets.token_urlsafe(32)
    now = clock.utc_now()
    db.add(UserToken(
        user_id=user_id,
        token_hash=hash_token(raw_token),
        token_type=token_type,
        expires_at=now + timedelta(hours=expires_in_hours),
        created_at=now,
    ))
    db.flush()
    return raw_token


def get_valid_token(db: Session, raw_token: str, token_type: str) -> Optional[UserToken]:
    return (
        db.query(UserToken)
        .filter(
            UserToken.token_hash == hash_token(raw_token),
            UserToken.token_type == token_type,
            UserToken.used_at.is_(None),
            UserToken.expires_at >= clock.utc_now(),
        )
        # Dos envios simultaneos del mismo enlace: solo el primero lo usa.
        .with_for_update()
        .first()
    )


def cancel_pending(db: Session, user_id: str) -> None:
    """Deja sin efecto todos los enlaces pendientes de una cuenta."""
    db.query(UserToken).filter(UserToken.user_id == user_id, UserToken.used_at.is_(None)).update(
        {"used_at": clock.utc_now()}, synchronize_session=False
    )
