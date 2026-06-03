from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    invite_status = Column(String, default="active", nullable=False)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    ponds = relationship("Pond", back_populates="user")
    alerts = relationship("Alert", back_populates="user")
    devices = relationship("Device", back_populates="user")
    settings = relationship("PondSettings", back_populates="user")
    pond_assignments = relationship(
        "PondAssignment",
        foreign_keys="PondAssignment.user_id",
        back_populates="user",
    )
    created_pond_assignments = relationship(
        "PondAssignment",
        foreign_keys="PondAssignment.created_by",
        back_populates="created_by_user",
    )
