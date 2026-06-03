from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.base import Base


class PondAssignment(Base):
    """
    Assigns a user to a pond with a specific role.
    Used for cross-owner access (e.g. technician assigned to a finca's pond).
    """

    __tablename__ = "pond_assignments"
    __table_args__ = (UniqueConstraint("user_id", "pond_id", name="uq_pond_assignment"),)

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    pond_id = Column(String, ForeignKey("ponds.pond_id"), index=True, nullable=False)
    role = Column(String, default="technician", nullable=False)
    created_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="pond_assignments",
    )
    created_by_user = relationship(
        "User",
        foreign_keys=[created_by],
        back_populates="created_pond_assignments",
    )
