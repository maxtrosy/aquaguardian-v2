"""
test_auth_jwt.py
----------------
Tests for JWT authentication and password hashing.
All tests run in memory mode (USE_DATABASE=false) — no real DB needed.
"""

import pytest
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    mask_token,
    verify_password,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _is_jwt(token: str) -> bool:
    parts = token.split(".")
    return len(parts) == 3 and all(parts)


def _login(client, email: str, password: str) -> dict:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


# ── Password hashing ──────────────────────────────────────────────────────────

def test_hash_password_returns_bcrypt():
    h = hash_password("mysecret")
    assert h.startswith("$2b$") or h.startswith("$2a$")


def test_verify_password_correct():
    h = hash_password("hunter2")
    assert verify_password("hunter2", h) is True


def test_verify_password_wrong():
    h = hash_password("hunter2")
    assert verify_password("wrong", h) is False


def test_verify_password_legacy_plain():
    assert verify_password("aquaguardian123", "plain:aquaguardian123") is True
    assert verify_password("wrong", "plain:aquaguardian123") is False


def test_hash_is_different_each_time():
    h1 = hash_password("same")
    h2 = hash_password("same")
    assert h1 != h2  # bcrypt salts are random


# ── JWT token creation / decoding ─────────────────────────────────────────────

def test_create_access_token_is_jwt():
    token = create_access_token("user-42", claims={"role": "admin"})
    assert _is_jwt(token)


def test_decode_access_token_returns_payload():
    token = create_access_token("user-42", claims={"email": "a@b.com", "role": "owner"})
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "user-42"
    assert payload["email"] == "a@b.com"
    assert payload["role"] == "owner"
    assert payload["type"] == "access"


def test_decode_invalid_token_returns_none():
    assert decode_access_token("not.a.token") is None
    assert decode_access_token("") is None
    assert decode_access_token("eyJ.bad.token") is None


def test_decode_tampered_token_returns_none():
    token = create_access_token("user-1")
    tampered = token[:-4] + "XXXX"
    assert decode_access_token(tampered) is None


def test_expired_token_returns_none():
    from datetime import timedelta
    token = create_access_token("user-exp", expires_delta=timedelta(seconds=-1))
    assert decode_access_token(token) is None


def test_mask_token():
    token = "eyJhbGciOiJIUzI1NiJ9.payload.sig"
    masked = mask_token(token)
    assert masked.startswith("eyJhbG")
    assert "payload" not in masked


# ── Login endpoint ────────────────────────────────────────────────────────────

def test_login_returns_jwt(client):
    data = _login(client, "admin@aquaguardian.com", "aquaguardian123")
    assert _is_jwt(data["auth"]["access_token"])


def test_login_response_shape(client):
    data = _login(client, "finca@aquaguardian.com", "finca12345")
    assert data["auth"]["token_type"] == "bearer"
    assert "expires_in" in data["auth"]
    assert data["auth"]["expires_in"] > 0
    assert data["user"]["id"] == "user-finca"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]


def test_login_wrong_password_returns_401(client):
    r = client.post("/auth/login", json={"email": "finca@aquaguardian.com", "password": "wrong"})
    assert r.status_code == 401


def test_login_unknown_email_returns_401(client):
    r = client.post("/auth/login", json={"email": "nobody@example.com", "password": "x"})
    assert r.status_code == 401


def test_login_no_password_hash_in_response(client):
    data = _login(client, "tecnico@aquaguardian.com", "tecnico123")
    assert "password" not in str(data)
    assert "password_hash" not in str(data)


# ── /auth/me with JWT ─────────────────────────────────────────────────────────

def test_auth_me_with_jwt(client):
    data = _login(client, "finca@aquaguardian.com", "finca12345")
    token = data["auth"]["access_token"]
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    me = r.json()
    assert me["id"] == "user-finca"
    assert me["email"] == "finca@aquaguardian.com"


def test_auth_me_with_invalid_jwt_falls_back_to_default(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    # Falls back to DEFAULT_USER_ID (dev-admin) — demo behaviour
    assert r.status_code == 200
    assert r.json()["id"] == "dev-admin"


def test_auth_me_with_expired_token_falls_back(client):
    from datetime import timedelta
    token = create_access_token("user-finca", expires_delta=timedelta(seconds=-1))
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    # Expired → falls back to default
    assert r.status_code == 200
    assert r.json()["id"] == "dev-admin"


# ── Legacy demo tokens ────────────────────────────────────────────────────────

def test_legacy_demo_token_still_works(client):
    """Legacy tokens work when ALLOW_DEMO_LOGIN=true (default)."""
    r = client.get("/auth/me", headers={"Authorization": "Bearer dev-token-user-finca"})
    assert r.status_code == 200
    assert r.json()["id"] == "user-finca"


def test_legacy_demo_token_disabled(client, monkeypatch):
    """Legacy tokens are rejected when ALLOW_DEMO_LOGIN=false."""
    import app.routes.deps as deps_mod
    import app.core.config as cfg_mod
    monkeypatch.setattr(cfg_mod.settings, "allow_demo_login", False)
    monkeypatch.setattr(deps_mod.settings, "allow_demo_login", False)
    r = client.get("/auth/me", headers={"Authorization": "Bearer dev-token-user-finca"})
    # Falls back to DEFAULT_USER_ID (not user-finca)
    assert r.status_code == 200
    assert r.json()["id"] == "dev-admin"


# ── JWT on protected endpoints ────────────────────────────────────────────────

def test_jwt_works_on_ponds(client):
    data = _login(client, "admin@aquaguardian.com", "aquaguardian123")
    token = data["auth"]["access_token"]
    r = client.get("/ponds", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200


def test_jwt_works_on_alerts(client):
    data = _login(client, "finca@aquaguardian.com", "finca12345")
    token = data["auth"]["access_token"]
    r = client.get("/alerts", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
