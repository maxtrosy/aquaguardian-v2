from datetime import datetime, timedelta
from typing import Optional, Tuple
import hashlib
import secrets

from sqlalchemy.orm import Session

from app.models.user_token import UserToken


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user_token(db: Session, user_id: str, token_type: str, expires_in_hours: int = 48) -> Tuple[str, UserToken]:
    raw_token = secrets.token_urlsafe(32)
    now = datetime.utcnow()
    row = UserToken(
        user_id=user_id,
        token_hash=hash_token(raw_token),
        token_type=token_type,
        expires_at=now + timedelta(hours=expires_in_hours),
        created_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return raw_token, row


def get_valid_token(db: Session, raw_token: str, token_type: str) -> Optional[UserToken]:
    row = (
        db.query(UserToken)
        .filter(UserToken.token_hash == hash_token(raw_token), UserToken.token_type == token_type)
        .first()
    )
    if not row or row.used_at is not None or row.expires_at < datetime.utcnow():
        return None
    return row


def mark_used(db: Session, row: UserToken) -> None:
    row.used_at = datetime.utcnow()
    db.commit()
