from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.clock import utc_now
from app.db.base import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    alert_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    pond_id = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    status = Column(String, default="active", nullable=False)
    resolved = Column(Boolean, default=False, nullable=False)
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(String, nullable=True)
    # Cuantas lecturas seguidas cayeron en esta misma alerta mientras estaba abierta.
    occurrences = Column(Integer, default=1, server_default="1", nullable=False)
    anomaly_score = Column(Float, nullable=True)
    # Codigos de todo lo que la fue sumando, separados por comas.
    flags = Column(String, nullable=True)
    # Como termino: "attended" o "false_alarm". NULL si nadie lo dijo.
    outcome = Column(String, nullable=True)
    # Lo mas grave de lo que ya se aviso por correo.
    notified_severity = Column(String, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    timestamp = Column(DateTime, default=utc_now, nullable=False)

    user = relationship("User", back_populates="alerts")
    recommendations = relationship(
        "Recommendation", back_populates="alert", cascade="all, delete-orphan", order_by="Recommendation.id"
    )
