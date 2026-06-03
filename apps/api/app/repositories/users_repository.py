from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User


DEMO_PASSWORDS = {
    "admin@aquaguardian.com": "aquaguardian123",
    "finca@aquaguardian.com": "finca12345",
    "tecnico@aquaguardian.com": "tecnico123",
}

DEMO_USERS = [
    {"id": "dev-admin", "email": "admin@aquaguardian.com", "name": "AquaGuardian Admin", "role": "admin"},
    {"id": "user-finca", "email": "finca@aquaguardian.com", "name": "Finca Demo", "role": "owner"},
    {"id": "user-tecnico", "email": "tecnico@aquaguardian.com", "name": "Técnico Demo", "role": "technician"},
]


def hash_demo_password(password: str) -> str:
    return "plain:{0}".format(password)


def verify_demo_password(password: str, password_hash: str) -> bool:
    return password_hash == hash_demo_password(password) or password_hash == password


def public_user(user: User) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, user_id: str, email: str, name: str, role: str, password: str) -> User:
    now = datetime.utcnow()
    user = User(
        id=user_id,
        email=email,
        name=name,
        role=role,
        password_hash=hash_demo_password(password),
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def seed_demo_users(db: Session) -> None:
    for item in DEMO_USERS:
        if get_user_by_email(db, item["email"]):
            continue
        create_user(
            db,
            user_id=item["id"],
            email=item["email"],
            name=item["name"],
            role=item["role"],
            password=DEMO_PASSWORDS[item["email"]],
        )
