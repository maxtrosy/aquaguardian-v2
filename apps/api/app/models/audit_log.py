from sqlalchemy import Column, DateTime, Integer, String, Text

from app.core.clock import utc_now
from app.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    actor_user_id = Column(String, index=True, nullable=True)
    action = Column(String, index=True, nullable=False)
    target_type = Column(String, index=True, nullable=False)
    target_id = Column(String, index=True, nullable=False)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, index=True, nullable=False)
