"""Utilidades para probar la API completa contra una base de datos de verdad.

Por defecto usa SQLite en memoria, con las claves foraneas activas. Si existe
TEST_DATABASE_URL usa ese PostgreSQL (asi corre en CI). Como cada prueba vacia
las tablas, el nombre de la base tiene que contener "test".
"""

import os
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import with_driver
from app.core.security import create_access_token, hash_password
from app.db.base import Base, import_models
from app.models.device import Device
from app.models.measurement import Measurement
from app.models.pond import Pond
from app.models.pond_assignment import PondAssignment
from app.models.user import User

PASSWORD = "clave-de-prueba-1"
_HASH = None


def password_hash() -> str:
    """bcrypt es lento a proposito: se calcula una sola vez por corrida."""
    global _HASH
    if _HASH is None:
        _HASH = hash_password(PASSWORD)
    return _HASH


def utc(**delta) -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(**delta)


def make_engine():
    import_models()
    url = with_driver(os.getenv("TEST_DATABASE_URL", "").strip())
    if url:
        if "test" not in (make_url(url).database or ""):
            raise RuntimeError("TEST_DATABASE_URL debe apuntar a una base cuyo nombre contenga 'test'")
        engine = create_engine(url)
        Base.metadata.create_all(engine)
        with engine.begin() as conn:
            for table in reversed(Base.metadata.sorted_tables):
                conn.execute(table.delete())
        return engine

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    return engine


class Api:
    """Cliente HTTP con usuarios, estanques y lecturas ya guardados en la base."""

    def __init__(self, app, engine):
        self.engine = engine
        self.Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        self.client = TestClient(app, raise_server_exceptions=False)
        self.statements = []
        event.listen(engine, "before_cursor_execute", self._record)

    def _record(self, _conn, _cursor, statement, *_):
        self.statements.append(statement)

    def close(self):
        event.remove(self.engine, "before_cursor_execute", self._record)
        self.engine.dispose()

    # ── Datos ────────────────────────────────────────────────────────────────
    def seed(self):
        now = utc()
        with self.Session() as db:
            for user_id, role in (
                ("admin", "admin"), ("duena", "owner"), ("otra", "owner"),
                ("tecnico", "technician"), ("lector", "viewer"),
            ):
                db.add(User(
                    id=user_id, email=f"{user_id}@example.com", name=user_id.title(), role=role,
                    password_hash=password_hash(), is_active=True, invite_status="active",
                    created_at=now, updated_at=now,
                ))
            db.flush()
            for pond_id, owner in (("norte", "duena"), ("sur", "duena"), ("ajeno", "otra")):
                db.add(Pond(pond_id=pond_id, user_id=owner, name=pond_id.title(), location="Finca",
                            status="normal", last_update=now, created_at=now, updated_at=now))
            db.flush()
            db.add(PondAssignment(user_id="tecnico", pond_id="norte", role="technician",
                                  created_by="admin", created_at=now, updated_at=now))
            db.add(PondAssignment(user_id="lector", pond_id="norte", role="viewer",
                                  created_by="admin", created_at=now, updated_at=now))
            db.add(Device(device_id="sensor-1", user_id="duena", pond_id="norte", name="Sensor",
                          status="online", last_seen=now, battery=80, created_at=now))
            db.commit()

    def add_history(self, pond_id: str, count: int):
        with self.Session() as db:
            db.add_all([
                Measurement(pond_id=pond_id, timestamp=utc(minutes=count - i), temperature=27, ph=7, oxygen=6,
                            dissolved_oxygen=6, turbidity=float(i), created_at=utc(minutes=count - i))
                for i in range(count)
            ])
            db.commit()

    def rows(self, model, **filters):
        with self.Session() as db:
            return db.query(model).filter_by(**filters).count()

    # ── HTTP ─────────────────────────────────────────────────────────────────
    def headers(self, user_id: str) -> dict:
        with self.Session() as db:
            user = db.get(User, user_id)
            claims = {"email": user.email, "role": user.role, "name": user.name}
        return {"Authorization": "Bearer " + create_access_token(user_id, claims=claims)}

    def call(self, method: str, path: str, user: str = None, **kwargs):
        headers = {**(self.headers(user) if user else {}), **kwargs.pop("headers", {})}
        return self.client.request(method, path, headers=headers, **kwargs)

    def get(self, path, user=None, **kw):
        return self.call("GET", path, user, **kw)

    def post(self, path, user=None, **kw):
        return self.call("POST", path, user, **kw)

    def put(self, path, user=None, **kw):
        return self.call("PUT", path, user, **kw)

    def patch(self, path, user=None, **kw):
        return self.call("PATCH", path, user, **kw)

    def delete(self, path, user=None, **kw):
        return self.call("DELETE", path, user, **kw)


NORMAL = {"temperature": 27, "ph": 7.2, "oxygen": 6.1, "turbidity": 18, "nitrite": 0.05, "ammonia": 0.08}
CRITICAL = {"temperature": 34, "ph": 5.7, "oxygen": 2.8, "turbidity": 85, "nitrite": 0.6, "ammonia": 0.7}


def reading(pond_id: str, base=None, **changes) -> dict:
    return {"pond_id": pond_id, **(base or NORMAL), **changes}
