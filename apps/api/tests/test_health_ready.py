"""Tests for /health, /ready, /version endpoints."""


def test_health_returns_200(client):
    r = client.get("/health")
    assert r.status_code == 200


def test_health_shape(client):
    data = client.get("/health").json()
    assert data["status"] == "ok"
    assert data["service"] == "aquaguardian-api"
    assert "version" in data
    assert "timestamp" in data
    assert "environment" in data
    assert "database_enabled" in data


def test_health_does_not_expose_secrets(client):
    text = client.get("/health").text
    assert "password" not in text.lower()
    assert "secret" not in text.lower()
    assert "DATABASE_URL" not in text
    assert "JWT_SECRET" not in text


def test_health_has_request_id(client):
    r = client.get("/health")
    data = r.json()
    # request_id in body and response header
    assert "request_id" in data
    assert "x-request-id" in r.headers


def test_health_accepts_custom_request_id(client):
    r = client.get("/health", headers={"X-Request-ID": "my-test-id-123"})
    assert r.headers.get("x-request-id") == "my-test-id-123"
    assert r.json()["request_id"] == "my-test-id-123"


def test_ready_returns_200_memory_mode(client):
    """In memory mode (USE_DATABASE=false), /ready must return 200."""
    r = client.get("/ready")
    assert r.status_code == 200


def test_ready_shape(client):
    data = client.get("/ready").json()
    assert data["status"] in ("ready", "not_ready")
    assert "checks" in data
    assert "database" in data["checks"]
    assert "ml" in data["checks"]
    assert "auth" in data["checks"]
    assert "timestamp" in data


def test_ready_database_skipped_in_memory_mode(client):
    data = client.get("/ready").json()
    assert data["checks"]["database"]["status"] == "skipped"


def test_ready_has_request_id(client):
    r = client.get("/ready")
    assert "request_id" in r.json()
    assert "x-request-id" in r.headers


def test_ready_does_not_expose_secrets(client):
    text = client.get("/ready").text
    assert "password" not in text.lower()
    assert "DATABASE_URL" not in text


def test_version_returns_200(client):
    assert client.get("/version").status_code == 200


def test_version_shape(client):
    data = client.get("/version").json()
    for field in ("name", "version", "environment", "git_sha", "build_time",
                  "storage", "database_enabled", "ml_model_enabled", "auth_mode",
                  "legacy_demo_login_enabled"):
        assert field in data, f"Missing field: {field}"


def test_version_does_not_expose_secrets(client):
    text = client.get("/version").text
    assert "DATABASE_URL" not in text
    assert "JWT_SECRET" not in text
    assert "password" not in text.lower()


def test_version_auth_mode_is_jwt(client):
    assert client.get("/version").json()["auth_mode"] == "jwt"
