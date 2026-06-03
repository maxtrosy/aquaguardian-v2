from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class Measurement(Base):
    __tablename__ = "measurements"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    pond_id = Column(String, ForeignKey("ponds.pond_id"), index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    temperature = Column(Float, nullable=False)
    ph = Column(Float, nullable=False)
    oxygen = Column(Float, nullable=False)
    dissolved_oxygen = Column(Float, nullable=False)
    turbidity = Column(Float, nullable=False)
    nitrite = Column(Float, default=0.0, nullable=False)
    ammonia = Column(Float, default=0.0, nullable=False)
    score = Column(Float, default=0.0, nullable=False)
    anomaly_score = Column(Float, default=0.0, nullable=False)
    threshold = Column(Float, default=0.4, nullable=False)
    is_anomaly = Column(Boolean, default=False, nullable=False)
    severity = Column(String, default="normal", nullable=False)
    status = Column(String, default="normal", nullable=False)
    model_version = Column(String, default="rules-mvp-v1", nullable=False)
    engine = Column(String, default="rules-fallback", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    pond = relationship("Pond", back_populates="measurements")
