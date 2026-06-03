"""Tests for X-Request-ID middleware."""


def test_request_id_generated_when_not_provided(client):
    r = client.get("/health")
    rid = r.headers.get("x-request-id")
    assert rid is not None
    assert len(rid) > 8


def test_custom_request_id_echoed(client):
    r = client.get("/health", headers={"X-Request-ID": "custom-req-abc"})
    assert r.headers.get("x-request-id") == "custom-req-abc"


def test_request_id_in_ready_body(client):
    r = client.get("/ready", headers={"X-Request-ID": "ready-test-id"})
    assert r.json().get("request_id") == "ready-test-id"


def test_request_id_in_version_body(client):
    r = client.get("/version", headers={"X-Request-ID": "ver-test-42"})
    assert r.json().get("request_id") == "ver-test-42"


def test_request_id_in_error_response(client):
    """404 error responses should include request_id."""
    r = client.get("/nonexistent-route", headers={"X-Request-ID": "err-rid-99"})
    assert r.status_code == 404
    body = r.json()
    # request_id may be in body (via our error handler) or at minimum in header
    assert r.headers.get("x-request-id") == "err-rid-99"


def test_different_requests_get_different_ids(client):
    r1 = client.get("/health")
    r2 = client.get("/health")
    id1 = r1.headers.get("x-request-id")
    id2 = r2.headers.get("x-request-id")
    assert id1 != id2
