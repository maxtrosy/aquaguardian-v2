from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class PondSettings(Base):
    __tablename__ = "pond_settings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    pond_id = Column(String, index=True, nullable=False)
    ph_min = Column(Float, default=6.5, nullable=False)
    ph_max = Column(Float, default=8.5, nullable=False)
    temperature_min = Column(Float, default=20.0, nullable=False)
    temperature_max = Column(Float, default=32.0, nullable=False)
    oxygen_min = Column(Float, default=4.0, nullable=False)
    turbidity_max = Column(Float, default=50.0, nullable=False)
    ammonia_max = Column(Float, default=0.5, nullable=False)
    nitrite_max = Column(Float, default=0.5, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="settings")
