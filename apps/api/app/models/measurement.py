# app/models/measurement.py

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from datetime import datetime

from app.db.base import Base


class Measurement(Base):
    __tablename__ = "measurements"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    pond_id = Column(String, index=True, nullable=False)

    temperature = Column(Float, nullable=False)
    ph = Column(Float, nullable=False)
    oxygen = Column(Float, nullable=False)
    dissolved_oxygen = Column(Float, nullable=False)
    turbidity = Column(Float, nullable=False)
    nitrite = Column(Float, default=0.0)
    ammonia = Column(Float, default=0.0)

    anomaly_score = Column(Float, default=0.0)
    threshold = Column(Float, default=0.4)
    is_anomaly = Column(Boolean, default=False)
    severity = Column(String, default="normal")
    status = Column(String, default="normal")
    model_version = Column(String, default="rules-mvp-v1")

    created_at = Column(DateTime, default=datetime.utcnow)