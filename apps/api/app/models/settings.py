from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, false, true
from sqlalchemy.orm import relationship

from app.core.clock import utc_now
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
    inference_frequency = Column(Integer, default=15, server_default="15", nullable=False)
    auto_alerts = Column(Boolean, default=True, server_default=true(), nullable=False)
    email_notifications = Column(Boolean, default=False, server_default=false(), nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, nullable=False)

    user = relationship("User", back_populates="settings")
