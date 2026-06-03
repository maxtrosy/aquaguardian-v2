"""
test_permissions.py
-------------------
Tests for role-based access control (Fase 7).
All tests run in memory mode — no real DB needed.
"""

import pytest
from app.routes.deps import CurrentUser, ROLE_ADMIN, ROLE_OWNER, ROLE_TECHNICIAN, ROLE_VIEWER
from app.core.permissions import can_access_pond, require_write_access, require_admin


# ── CurrentUser helpers ───────────────────────────────────────────────────────

def test_current_user_is_admin():
    u = CurrentUser(id="u1", role=ROLE_ADMIN)
    assert u.is_admin() is True


def test_current_user_owner_not_admin():
    u = CurrentUser(id="u1", role=ROLE_OWNER)
    assert u.is_admin() is False


def test_current_user_can_write_roles():
    for role in (ROLE_ADMIN, ROLE_OWNER, ROLE_TECHNICIAN):
        assert CurrentUser(id="x", role=role).can_write() is True


def test_viewer_cannot_write():
    u = CurrentUser(id="x", role=ROLE_VIEWER)
    assert u.can_write() is False


def test_inactive_user_raises_403():
    from fastapi import HTTPException
    u = CurrentUser(id="x", role=ROLE_OWNER, is_active=False)
    with pytest.raises(HTTPException) as exc:
        u.check_active()
    assert exc.value.status_code == 403


def test_active_user_check_passes():
    u = CurrentUser(id="x", role=ROLE_OWNER, is_active=True)
    u.check_active()  # no exception


# ── can_access_pond ───────────────────────────────────────────────────────────

def test_admin_can_access_any_pond():
    admin = CurrentUser(id="admin-1", role=ROLE_ADMIN)
    assert can_access_pond(admin, pond_owner_id="other-user") is True


def test_owner_can_access_own_pond():
    owner = CurrentUser(id="finca-user", role=ROLE_OWNER)
    assert can_access_pond(owner, pond_owner_id="finca-user") is True


def test_owner_cannot_access_foreign_pond():
    owner = CurrentUser(id="finca-user", role=ROLE_OWNER)
    assert can_access_pond(owner, pond_owner_id="other-user") is False


def test_technician_cannot_access_unassigned_pond():
    tech = CurrentUser(id="tech-1", role=ROLE_TECHNICIAN)
    # No DB and not the owner → False
    assert can_access_pond(tech, pond_owner_id="finca-user") is False


def test_viewer_cannot_access_foreign_pond():
    viewer = CurrentUser(id="viewer-1", role=ROLE_VIEWER)
    assert can_access_pond(viewer, pond_owner_id="finca-user") is False


# ── Endpoint permission tests (memory mode) ───────────────────────────────────

def _login_token(client, email: str, password: str) -> dict:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['auth']['access_token']}"}


def test_admin_can_list_ponds(client, admin_headers):
    r = client.get("/ponds", headers=admin_headers)
    assert r.status_code == 200


def test_owner_can_list_ponds(client, finca_headers):
    r = client.get("/ponds", headers=finca_headers)
    assert r.status_code == 200


def test_technician_can_list_ponds(client, tecnico_headers):
    r = client.get("/ponds", headers=tecnico_headers)
    assert r.status_code == 200


def test_admin_can_create_pond(client, admin_headers):
    r = client.post("/ponds", headers=admin_headers, json={
        "pond_id": "admin-test-pond",
        "name": "Admin Test Pond",
        "location": "Test",
    })
    assert r.status_code == 200


def test_owner_can_create_pond(client, finca_headers):
    r = client.post("/ponds", headers=finca_headers, json={
        "pond_id": "finca-new-pond",
        "name": "New Finca Pond",
        "location": "Finca",
    })
    assert r.status_code == 200


def test_delete_pond_admin_only(client, admin_headers, finca_headers):
    # Admin can delete their own pond (404 because it doesn't exist in this test)
    r = client.delete("/ponds/nonexistent-pond", headers=admin_headers)
    assert r.status_code == 404  # not found, but not 403

    # Finca (owner role) gets 403 trying to delete
    r = client.delete("/ponds/pond-004", headers=finca_headers)
    assert r.status_code == 403


def test_viewer_cannot_create_pond(client):
    """Simulate a viewer token via monkeypatch."""
    from app.core.security import create_access_token
    viewer_token = create_access_token("viewer-user", claims={"role": ROLE_VIEWER, "name": "Viewer"})
    headers = {"Authorization": f"Bearer {viewer_token}"}
    r = client.post("/ponds", headers=headers, json={
        "pond_id": "viewer-pond",
        "name": "Viewer Pond",
        "location": "Nowhere",
    })
    assert r.status_code == 403


def test_viewer_can_read_ponds(client):
    """Viewers can list (GET is open to all roles)."""
    from app.core.security import create_access_token
    viewer_token = create_access_token("dev-admin", claims={"role": ROLE_VIEWER, "name": "Viewer"})
    headers = {"Authorization": f"Bearer {viewer_token}"}
    r = client.get("/ponds", headers=headers)
    assert r.status_code == 200


# ── User isolation ────────────────────────────────────────────────────────────

def test_owner_sees_only_own_ponds(client, finca_headers, admin_headers):
    """Finca user should not see admin's ponds in memory mode."""
    finca_ponds = {p["pond_id"] for p in client.get("/ponds", headers=finca_headers).json()}
    admin_ponds = {p["pond_id"] for p in client.get("/ponds", headers=admin_headers).json()}
    # In memory mode each user has isolated data; sets must be disjoint
    assert finca_ponds.isdisjoint(admin_ponds)


# ── Legacy token respect ALLOW_DEMO_LOGIN ─────────────────────────────────────

def test_legacy_token_works_with_allow_demo_login_true(client):
    r = client.get("/ponds", headers={"Authorization": "Bearer dev-token-user-finca"})
    assert r.status_code == 200


def test_legacy_token_blocked_when_allow_demo_login_false(client, monkeypatch):
    import app.routes.deps as deps_mod
    import app.core.config as cfg_mod
    monkeypatch.setattr(cfg_mod.settings, "allow_demo_login", False)
    monkeypatch.setattr(deps_mod.settings, "allow_demo_login", False)
    # Falls back to default user (dev-admin), NOT user-finca
    r = client.get("/auth/me", headers={"Authorization": "Bearer dev-token-user-finca"})
    assert r.status_code == 200
    assert r.json()["id"] == "dev-admin"  # fallback, not finca


# ── Invalid / expired token ───────────────────────────────────────────────────

def test_invalid_token_falls_back_to_default(client):
    r = client.get("/ponds", headers={"Authorization": "Bearer totally.invalid.token"})
    assert r.status_code == 200  # Falls back to dev-admin (demo mode)


def test_no_token_falls_back_to_default(client):
    r = client.get("/ponds")
    assert r.status_code == 200  # Demo fallback


# ── assert_pond_access helper ─────────────────────────────────────────────────

def test_assert_pond_access_raises_for_non_owner():
    from fastapi import HTTPException
    from app.core.permissions import assert_pond_access
    user = CurrentUser(id="u1", role=ROLE_OWNER)
    with pytest.raises(HTTPException) as exc:
        assert_pond_access(user, pond_owner_id="other-user")
    assert exc.value.status_code == 403


def test_assert_pond_access_passes_for_admin():
    from app.core.permissions import assert_pond_access
    admin = CurrentUser(id="admin", role=ROLE_ADMIN)
    assert_pond_access(admin, pond_owner_id="someone-else")  # no exception


def test_viewer_cannot_create_measurement(client):
    from app.core.security import create_access_token
    viewer_token = create_access_token("user-finca", claims={"role": ROLE_VIEWER, "name": "Viewer"})
    headers = {"Authorization": f"Bearer {viewer_token}"}
    response = client.post("/measurements", headers=headers, json={
        "pond_id": "finca-pond-001",
        "temperature": 27,
        "ph": 7.2,
        "oxygen": 6.1,
        "turbidity": 18,
        "nitrite": 0.05,
        "ammonia": 0.08,
    })
    assert response.status_code == 403


def test_viewer_cannot_resolve_alert(client):
    from app.core.security import create_access_token
    viewer_token = create_access_token("dev-admin", claims={"role": ROLE_VIEWER, "name": "Viewer"})
    headers = {"Authorization": f"Bearer {viewer_token}"}
    response = client.patch("/alerts/alert-001/resolve", headers=headers)
    assert response.status_code == 403


def test_viewer_cannot_update_settings(client):
    from app.core.security import create_access_token
    viewer_token = create_access_token("user-finca", claims={"role": ROLE_VIEWER, "name": "Viewer"})
    headers = {"Authorization": f"Bearer {viewer_token}"}
    response = client.put("/settings/finca-pond-001", headers=headers, json={"ph_min": 6.8})
    assert response.status_code == 403


def test_owner_can_create_measurement(client, finca_headers):
    pond_id = client.get("/ponds", headers=finca_headers).json()[0]["pond_id"]
    response = client.post("/measurements", headers=finca_headers, json={
        "pond_id": pond_id,
        "temperature": 27,
        "ph": 7.2,
        "oxygen": 6.1,
        "turbidity": 18,
        "nitrite": 0.05,
        "ammonia": 0.08,
    })
    assert response.status_code == 200
