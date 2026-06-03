from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    alert_id = Column(String, ForeignKey("alerts.alert_id"), index=True, nullable=False)
    text = Column(String, nullable=False)
    priority = Column(String, default="medium", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    alert = relationship("Alert", back_populates="recommendations")
