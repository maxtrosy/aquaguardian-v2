"""Errores, cabeceras y trazas de la capa HTTP."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import data_service


@pytest.fixture
def broken(monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("detalle interno que no debe salir")

    monkeypatch.setattr(data_service, "list_ponds", boom)
    return TestClient(app, raise_server_exceptions=False)


def test_unexpected_error_reaches_the_browser_with_cors_and_request_id(broken):
    response = broken.get("/ponds", headers={"Origin": "http://localhost:5173", "X-Request-ID": "rastro-1"})
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error", "request_id": "rastro-1"}
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["x-request-id"] == "rastro-1"


def test_unexpected_errors_are_counted(broken):
    before = broken.get("/metrics/simple").json()["requests_by_status"]["5xx"]
    broken.get("/ponds")
    assert broken.get("/metrics/simple").json()["requests_by_status"]["5xx"] == before + 1


@pytest.mark.parametrize("value", ["a" * 500, "id con espacios", "x\\nfalso=1"])
def test_strange_request_id_is_replaced(client, value):
    assert client.get("/health", headers={"X-Request-ID": value}).headers["x-request-id"] != value


def test_security_headers(client):
    headers = client.get("/ponds").headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["cache-control"] == "no-store"


def test_big_answers_are_compressed(client):
    response = client.get("/history/pond-001", headers={"Accept-Encoding": "gzip"})
    assert response.headers["content-encoding"] == "gzip"


def test_docs_still_open(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


@pytest.mark.parametrize("environment", ["staging", " Production ", "PRODUCTION"])
def test_only_local_environments_accept_anonymous_requests(client, monkeypatch, environment):
    from app.core.config import Settings, settings

    monkeypatch.setattr(settings, "environment", environment)
    assert client.get("/ponds").status_code == 401
    monkeypatch.setattr(Settings, "environment", environment)
    monkeypatch.setattr(Settings, "jwt_secret_key", "changeme")
    if "prod" in environment.lower():
        with pytest.raises(RuntimeError):
            Settings()


def test_docs_mark_the_routes_that_need_a_token(api):
    paths = api.get("/openapi.json").json()["paths"]

    assert paths["/ponds"]["get"]["security"] == [{"HTTPBearer": []}]
    assert paths["/admin/users"]["get"]["security"] == [{"HTTPBearer": []}]
    assert "security" not in paths["/health"]["get"]
    assert "security" not in paths["/auth/login"]["post"]
