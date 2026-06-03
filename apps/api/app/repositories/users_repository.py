from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User


DEMO_PASSWORDS = {
    "admin@aquaguardian.com": "aquaguardian123",
    "finca@aquaguardian.com": "finca12345",
    "tecnico@aquaguardian.com": "tecnico123",
}

DEMO_USERS = [
    {"id": "dev-admin",    "email": "admin@aquaguardian.com", "name": "AquaGuardian Admin", "role": "admin"},
    {"id": "user-finca",   "email": "finca@aquaguardian.com", "name": "Finca Demo",         "role": "owner"},
    {"id": "user-tecnico", "email": "tecnico@aquaguardian.com", "name": "Técnico Demo",     "role": "technician"},
]


def public_user(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "invite_status": getattr(user, "invite_status", "active"),
        "last_login_at": user.last_login_at.isoformat() if getattr(user, "last_login_at", None) else None,
        "created_at": user.created_at.isoformat() if getattr(user, "created_at", None) else None,
        "updated_at": user.updated_at.isoformat() if getattr(user, "updated_at", None) else None,
    }


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def list_users(db: Session) -> List[User]:
    return db.query(User).order_by(User.created_at.asc()).all()


def count_active_admins(db: Session) -> int:
    return db.query(User).filter(User.role == "admin", User.is_active == True).count()  # noqa: E712


def create_user(
    db: Session,
    user_id: str,
    email: str,
    name: str,
    role: str,
    password: str,
) -> User:
    now = datetime.utcnow()
    user = User(
        id=user_id,
        email=email,
        name=name,
        role=role,
        password_hash=hash_password(password),
        is_active=True,
        invite_status="active",
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_invited_user(db: Session, user_id: str, email: str, name: str, role: str) -> User:
    now = datetime.utcnow()
    user = User(
        id=user_id,
        email=email,
        name=name,
        role=role,
        password_hash=hash_password("pending-invite"),
        is_active=False,
        invite_status="pending_invite",
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user: User, data: Dict[str, Any]) -> User:
    for field in ("email", "name", "role", "invite_status"):
        if field in data and data[field] is not None:
            setattr(user, field, data[field])
    user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    return user


def set_active(db: Session, user: User, is_active: bool, invite_status: Optional[str] = None) -> User:
    user.is_active = is_active
    if invite_status:
        user.invite_status = invite_status
    user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    return user


def set_password(db: Session, user: User, password: str, invite_status: str = "active") -> User:
    user.password_hash = hash_password(password)
    user.is_active = True
    user.invite_status = invite_status
    user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    return user


def record_login(db: Session, user: User) -> None:
    user.last_login_at = datetime.utcnow()
    db.commit()


def seed_demo_users(db: Session) -> None:
    """Seed demo users with bcrypt hashes. Upgrades plain: hashes if found."""
    for item in DEMO_USERS:
        existing = get_user_by_email(db, item["email"])
        pw = DEMO_PASSWORDS[item["email"]]
        if existing:
            # Upgrade legacy plain: hash to bcrypt
            if existing.password_hash.startswith("plain:"):
                existing.password_hash = hash_password(pw)
                existing.updated_at = datetime.utcnow()
                db.commit()
            continue
        create_user(
            db,
            user_id=item["id"],
            email=item["email"],
            name=item["name"],
            role=item["role"],
            password=pw,
        )
