from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import relationship

from app.core.clock import utc_now
from app.db.base import Base


class Measurement(Base):
    __tablename__ = "measurements"
    __table_args__ = (
        # El historial y la ultima lectura siempre se piden por estanque y fecha.
        Index("ix_measurements_pond_timestamp", "pond_id", "timestamp"),
        # Un sensor que reenvia una lectura no la guarda dos veces.
        Index("ux_measurements_device_timestamp", "device_id", "timestamp", unique=True),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    pond_id = Column(String, ForeignKey("ponds.pond_id"), index=True, nullable=False)
    # Sensor que la envio. NULL si la escribio una persona.
    device_id = Column(String, nullable=True)
    # Cuando se midio. `created_at` es cuando llego.
    timestamp = Column(DateTime, default=utc_now, nullable=False)
    # NULL es "no se midio", que no es lo mismo que cero.
    temperature = Column(Float, nullable=True)
    ph = Column(Float, nullable=True)
    oxygen = Column(Float, nullable=True)
    dissolved_oxygen = Column(Float, nullable=True)
    turbidity = Column(Float, nullable=True)
    nitrite = Column(Float, nullable=True)
    ammonia = Column(Float, nullable=True)
    score = Column(Float, default=0.0, nullable=False)
    anomaly_score = Column(Float, default=0.0, nullable=False)
    threshold = Column(Float, default=0.4, nullable=False)
    is_anomaly = Column(Boolean, default=False, nullable=False)
    severity = Column(String, default="normal", nullable=False)
    status = Column(String, default="normal", nullable=False)
    model_version = Column(String, default="rules-v2", nullable=False)
    engine = Column(String, default="rules-fallback", nullable=False)
    # Codigos de lo que estaba fuera de rango, separados por comas. NULL en filas viejas.
    flags = Column(String, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    pond = relationship("Pond", back_populates="measurements")
