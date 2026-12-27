from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.clock import utc_now
from app.db.base import Base


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    device_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    pond_id = Column(String, index=True, nullable=False)
    name = Column(String, nullable=False)
    status = Column(String, default="online", nullable=False)
    # Todo lo que sigue es de la ultima lectura que mando. NULL si no lo ha dicho.
    last_seen = Column(DateTime, nullable=True)
    battery = Column(Integer, nullable=True)
    voltage = Column(Float, nullable=True)
    signal_dbm = Column(Integer, nullable=True)
    # De la clave solo se guarda la huella: se muestra completa una vez, al crearla.
    key_hash = Column(String, unique=True, index=True, nullable=True)
    key_hint = Column(String, nullable=True)
    key_created_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    user = relationship("User", back_populates="devices")
