from datetime import datetime
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.db.base import Base, import_models
from app.models.pond import Pond
from app.models.pond_assignment import PondAssignment
from app.models.settings import PondSettings
from app.models.user import User
from app.schemas.measurement import MeasurementCreate
from app.services import data_service


@contextmanager
def _db_session():
    import_models()
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(engine)


def _user(user_id, role):
    now = datetime.utcnow()
    return User(
        id=user_id,
        email=f"{user_id}@example.com",
        name=user_id,
        role=role,
        password_hash="test-hash",
        is_active=True,
        invite_status="active",
        created_at=now,
        updated_at=now,
    )


def _measurement(ph=8.2):
    return MeasurementCreate(
        pond_id="pond-004",
        temperature=28.0,
        ph=ph,
        oxygen=6.0,
        turbidity=20.0,
    )


def _seed_owner_pond_and_override(db):
    now = datetime.utcnow()
    db.add_all(
        [
            _user("owner-user", "owner"),
            _user("admin-user", "admin"),
            _user("tech-user", "technician"),
            Pond(
                pond_id="pond-004",
                user_id="owner-user",
                name="Pond 004",
                location="Test farm",
                status="normal",
                last_update=now,
                created_at=now,
                updated_at=now,
            ),
            PondSettings(
                user_id="owner-user",
                pond_id="pond-004",
                ph_max=7.6,
                turbidity_max=30.0,
                created_at=now,
                updated_at=now,
            ),
            PondSettings(
                user_id="admin-user",
                pond_id="__global__",
                ph_max=8.5,
                created_at=now,
                updated_at=now,
            ),
            PondSettings(
                user_id="tech-user",
                pond_id="__global__",
                ph_max=8.5,
                created_at=now,
                updated_at=now,
            ),
            PondAssignment(
                user_id="tech-user",
                pond_id="pond-004",
                role="technician",
                created_by="admin-user",
                created_at=now,
                updated_at=now,
            ),
        ]
    )
    db.commit()


def test_admin_measurement_uses_pond_owner_override_in_database(monkeypatch):
    monkeypatch.setattr(data_service.settings, "use_database", True)
    monkeypatch.setattr(data_service.settings, "database_url", "sqlite://")
    with _db_session() as db:
        _seed_owner_pond_and_override(db)

        result = data_service.create_measurement("admin-user", _measurement(), db=db, is_admin=True)

        assert result["analysis"]["is_anomaly"] is True
        assert result["alert"] is not None
        assert result["alert"]["pond_id"] == "pond-004"


def test_technician_measurement_uses_pond_owner_override_in_database(monkeypatch):
    monkeypatch.setattr(data_service.settings, "use_database", True)
    monkeypatch.setattr(data_service.settings, "database_url", "sqlite://")
    with _db_session() as db:
        _seed_owner_pond_and_override(db)

        result = data_service.create_measurement("tech-user", _measurement(), db=db)

        assert result["analysis"]["is_anomaly"] is True
        assert result["alert"] is not None
        assert result["alert"]["pond_id"] == "pond-004"
