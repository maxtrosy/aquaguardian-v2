import os

import pytest
from fastapi.testclient import TestClient


os.environ["USE_DATABASE"] = "false"
os.environ.pop("DATABASE_URL", None)
os.environ.setdefault("ENVIRONMENT", "development")

from app.main import app  # noqa: E402
from app.services import demo_store  # noqa: E402


@pytest.fixture(autouse=True)
def reset_demo_store():
    demo_store.USER_DATA.clear()
    demo_store.seed_demo_data()
    try:
        from app.services import admin_service
        admin_service.MEMORY_TOKENS.clear()
        admin_service.MEMORY_AUDIT_LOGS.clear()
    except Exception:
        pass
    yield


@pytest.fixture
def client():
    return TestClient(app)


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
