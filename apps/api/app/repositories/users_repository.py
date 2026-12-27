from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core import clock
from app.core.security import hash_password, unusable_password
from app.models.user import User


def public_user(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "invite_status": user.invite_status,
        "last_login_at": clock.iso(user.last_login_at),
        "created_at": clock.iso(user.created_at),
        "updated_at": clock.iso(user.updated_at),
    }


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def list_users(db: Session) -> List[User]:
    return db.query(User).order_by(User.created_at.asc()).all()


def count_active_admins(db: Session) -> int:
    return db.query(User).filter(User.role == "admin", User.is_active.is_(True)).count()


def _add(db: Session, user_id: str, email: str, name: str, role: str, **state: Any) -> User:
    now = clock.utc_now()
    user = User(id=user_id, email=email, name=name, role=role, created_at=now, updated_at=now, **state)
    db.add(user)
    db.flush()
    return user


def create_user(db: Session, user_id: str, email: str, name: str, role: str, password: str) -> User:
    return _add(
        db, user_id, email, name, role,
        password_hash=hash_password(password), is_active=True, invite_status="active",
    )


def create_invited_user(db: Session, user_id: str, email: str, name: str, role: str) -> User:
    """La cuenta existe, pero ninguna contrasena la abre hasta aceptar la invitacion."""
    return _add(
        db, user_id, email, name, role,
        password_hash=unusable_password(), is_active=False, invite_status="pending_invite",
    )


def update_user(db: Session, user: User, data: Dict[str, Any]) -> User:
    for field in ("email", "name", "role"):
        if data.get(field) is not None:
            setattr(user, field, data[field])
    user.updated_at = clock.utc_now()
    db.flush()
    return user


def set_state(db: Session, user: User, is_active: bool, invite_status: str) -> User:
    user.is_active = is_active
    user.invite_status = invite_status
    user.updated_at = clock.utc_now()
    db.flush()
    return user


def set_password(db: Session, user: User, password: str) -> User:
    """Cambia la contrasena y cierra las sesiones anteriores. No activa la cuenta."""
    user.password_hash = hash_password(password)
    user.password_changed_at = user.updated_at = clock.utc_now()
    db.flush()
    return user


def record_login(db: Session, user: User) -> None:
    user.last_login_at = clock.utc_now()
    db.flush()
