from datetime import datetime
from typing import Optional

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
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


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
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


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
