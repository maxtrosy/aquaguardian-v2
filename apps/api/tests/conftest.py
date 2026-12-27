import os
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient


os.environ["USE_DATABASE"] = "false"
os.environ.pop("DATABASE_URL", None)
os.environ.setdefault("ENVIRONMENT", "development")

from app.main import app  # noqa: E402
from app.core import rate_limit  # noqa: E402
from app.services import admin_service, demo_store  # noqa: E402


DEMO_USERS = deepcopy(demo_store.USERS)


@pytest.fixture(autouse=True)
def reset_demo_store():
    demo_store.USERS.clear()
    demo_store.USERS.update(deepcopy(DEMO_USERS))
    demo_store.USER_DATA.clear()
    demo_store.seed_demo_data()
    admin_service.MEMORY_TOKENS.clear()
    admin_service.MEMORY_AUDIT_LOGS.clear()
    rate_limit.reset_all()
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def api(monkeypatch):
    """API completa sobre una base de datos (ver dbkit.py), como en produccion."""
    from app.core.config import settings
    from app.db.session import get_db
    from tests.dbkit import Api, make_engine

    monkeypatch.setattr(settings, "use_database", True)
    monkeypatch.setattr(settings, "database_url", "sqlite://")
    kit = Api(app, make_engine())

    def session():
        db = kit.Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = session
    try:
        kit.seed()
        yield kit
    finally:
        app.dependency_overrides.pop(get_db, None)
        kit.close()


def login(client, email: str, password: str):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()


def auth_headers(token: str):
    return {"Authorization": "Bearer {0}".format(token)}


@pytest.fixture
def admin_login(client):
    return login(client, "admin@aquaguardian.com", "aquaguardian123")


@pytest.fixture
def finca_login(client):
    return login(client, "finca@aquaguardian.com", "finca12345")


@pytest.fixture
def tecnico_login(client):
    return login(client, "tecnico@aquaguardian.com", "tecnico123")


@pytest.fixture
def admin_headers(admin_login):
    return auth_headers(admin_login["auth"]["access_token"])


@pytest.fixture
def finca_headers(finca_login):
    return auth_headers(finca_login["auth"]["access_token"])


@pytest.fixture
def tecnico_headers(tecnico_login):
    return auth_headers(tecnico_login["auth"]["access_token"])
