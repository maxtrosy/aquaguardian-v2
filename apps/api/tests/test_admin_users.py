from datetime import datetime, timedelta

from app.services import admin_service


def test_admin_can_list_users(client, admin_headers):
    response = client.get("/admin/users", headers=admin_headers)
    assert response.status_code == 200
    assert any(user["id"] == "dev-admin" for user in response.json())


def test_non_admin_cannot_list_users(client, finca_headers):
    response = client.get("/admin/users", headers=finca_headers)
    assert response.status_code == 403


def test_admin_can_create_user_and_generates_invite_token(client, admin_headers):
    response = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "viewer@example.com", "name": "Viewer Example", "role": "viewer"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["email"] == "viewer@example.com"
    assert data["is_active"] is False
    assert data["invite_status"] == "pending_invite"
    assert data["invite_token"]


def test_create_user_calls_invitation_email(client, admin_headers, monkeypatch):
    calls = []

    def fake_send(email, name, url):
        calls.append((email, name, url))

    monkeypatch.setattr(admin_service.email_service, "send_invitation_email", fake_send)
    response = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "mailcheck@example.com", "name": "Mail Check", "role": "viewer"},
    )

    assert response.status_code == 200
    assert calls
    assert calls[0][0] == "mailcheck@example.com"
    assert "/accept-invite?token=" in calls[0][2]


def test_resend_invite_calls_invitation_email(client, admin_headers, monkeypatch):
    calls = []
    monkeypatch.setattr(admin_service.email_service, "send_invitation_email", lambda email, name, url: calls.append((email, name, url)))
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "resendinvite@example.com", "name": "Resend Invite", "role": "viewer"},
    ).json()
    calls.clear()

    response = client.post(f"/admin/users/{created['id']}/resend-invite", headers=admin_headers)

    assert response.status_code == 200
    assert calls
    assert calls[0][0] == "resendinvite@example.com"


def test_force_password_reset_calls_reset_email(client, admin_headers, monkeypatch):
    calls = []
    monkeypatch.setattr(admin_service.email_service, "send_password_reset_email", lambda email, name, url: calls.append((email, name, url)))
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "forcereset@example.com", "name": "Force Reset", "role": "viewer"},
    ).json()

    response = client.post(f"/admin/users/{created['id']}/force-password-reset", headers=admin_headers)

    assert response.status_code == 200
    assert calls
    assert calls[0][0] == "forcereset@example.com"


def test_create_user_email_failure_returns_503(client, admin_headers, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("Failed to send email with Resend")

    monkeypatch.setattr(admin_service.email_service, "send_invitation_email", fail)
    response = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "emailfail@example.com", "name": "Email Fail", "role": "viewer"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Failed to send email with Resend"


def test_accept_invite_sets_password_and_activates_user(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "newowner@example.com", "name": "New Owner", "role": "owner"},
    ).json()
    token = created["invite_token"]
    response = client.post("/auth/accept-invite", json={"token": token, "password": "new-pass-123"})
    assert response.status_code == 200

    login = client.post("/auth/login", json={"email": "newowner@example.com", "password": "new-pass-123"})
    assert login.status_code == 200


def test_forgot_password_does_not_reveal_unknown_email(client):
    known = client.post("/auth/forgot-password", json={"email": "admin@aquaguardian.com"})
    unknown = client.post("/auth/forgot-password", json={"email": "missing@example.com"})
    assert known.status_code == 200
    assert unknown.status_code == 200
    assert known.json() == {"ok": True}
    assert unknown.json() == {"ok": True}


def test_reset_password_with_valid_token(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "resetme@example.com", "name": "Reset Me", "role": "viewer"},
    ).json()
    user_id = created["id"]
    reset = client.post(f"/admin/users/{user_id}/force-password-reset", headers=admin_headers).json()

    response = client.post("/auth/reset-password", json={"token": reset["token"], "password": "reset-pass-123"})
    assert response.status_code == 200

    login = client.post("/auth/login", json={"email": "resetme@example.com", "password": "reset-pass-123"})
    assert login.status_code == 200


def test_reset_password_with_expired_token_fails(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "expired@example.com", "name": "Expired", "role": "viewer"},
    ).json()
    token = created["invite_token"]
    admin_service.MEMORY_TOKENS[admin_service.token_hash(token)]["expires_at"] = datetime.utcnow() - timedelta(minutes=1)

    response = client.post("/auth/accept-invite", json={"token": token, "password": "new-pass-123"})
    assert response.status_code == 400


def test_viewer_cannot_create_users(client):
    token = __import__("app.core.security", fromlist=["create_access_token"]).create_access_token(
        "viewer-user",
        claims={"role": "viewer", "name": "Viewer"},
    )
    response = client.post(
        "/admin/users",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": "blocked@example.com", "name": "Blocked", "role": "viewer"},
    )
    assert response.status_code == 403


def test_admin_can_assign_pond(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "tech2@example.com", "name": "Tech Two", "role": "technician"},
    ).json()

    response = client.post(
        f"/admin/users/{created['id']}/pond-assignments",
        headers=admin_headers,
        json={"pond_id": "pond-001", "role": "technician"},
    )
    assert response.status_code == 200
    assert response.json()["pond_id"] == "pond-001"
    assert response.json()["pond_name"] == "Estanque Principal"


def test_admin_users_returns_assignment_array_contract(client, admin_headers):
    response = client.get("/admin/users", headers=admin_headers)

    assert response.status_code == 200
    users = response.json()
    assert isinstance(users, list)
    assert all(isinstance(user["pond_assignments"], list) for user in users)
    assert any(user["id"] == "user-finca" and user["pond_assignments"] == [] for user in users)


def test_admin_user_detail_returns_explicit_assignments(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "zahir@example.com", "name": "Zahir", "role": "technician"},
    ).json()
    for pond_id in ("pond-001", "pond-002"):
        response = client.post(
            f"/admin/users/{created['id']}/pond-assignments",
            headers=admin_headers,
            json={"pond_id": pond_id, "role": "technician"},
        )
        assert response.status_code == 200

    detail = client.get(f"/admin/users/{created['id']}", headers=admin_headers)

    assert detail.status_code == 200
    assignments = detail.json()["pond_assignments"]
    assert assignments == [
        {"pond_id": "pond-001", "pond_name": "Estanque Principal"},
        {"pond_id": "pond-002", "pond_name": "Estanque Juveniles"},
    ]

    users = client.get("/admin/users", headers=admin_headers).json()
    zahir = next(item for item in users if item["id"] == created["id"])
    assert zahir["pond_assignments"] == assignments
    assert any(item["pond_id"] == "pond-001" and item["access_source"] == "assignment" for item in zahir["effective_ponds"])


def test_admin_assignment_post_delete_and_no_duplicates(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "assignments@example.com", "name": "Assignments", "role": "viewer"},
    ).json()

    first = client.post(
        f"/admin/users/{created['id']}/pond-assignments",
        headers=admin_headers,
        json={"pond_id": "pond-001", "role": "viewer"},
    )
    duplicate = client.post(
        f"/admin/users/{created['id']}/pond-assignments",
        headers=admin_headers,
        json={"pond_id": "pond-001", "role": "viewer"},
    )

    assert first.status_code == 200
    assert duplicate.status_code == 200
    detail = client.get(f"/admin/users/{created['id']}", headers=admin_headers).json()
    assert detail["pond_assignments"] == [{"pond_id": "pond-001", "pond_name": "Estanque Principal"}]

    removed = client.delete(
        f"/admin/users/{created['id']}/pond-assignments/pond-001",
        headers=admin_headers,
    )
    assert removed.status_code == 200
    detail_after = client.get(f"/admin/users/{created['id']}", headers=admin_headers).json()
    assert detail_after["pond_assignments"] == []


def test_non_admin_with_assignment_can_list_assigned_ponds(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "assignedviewer@example.com", "name": "Assigned Viewer", "role": "viewer"},
    ).json()
    client.post("/auth/accept-invite", json={"token": created["invite_token"], "password": "viewer-pass-123"})
    client.post(
        f"/admin/users/{created['id']}/pond-assignments",
        headers=admin_headers,
        json={"pond_id": "pond-001", "role": "viewer"},
    )

    login = client.post("/auth/login", json={"email": "assignedviewer@example.com", "password": "viewer-pass-123"}).json()
    headers = {"Authorization": f"Bearer {login['auth']['access_token']}"}
    ponds = client.get("/ponds", headers=headers)

    assert ponds.status_code == 200
    assert any(item["pond_id"] == "pond-001" for item in ponds.json())


def test_deactivate_keeps_user_and_sets_disabled(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "disableme@example.com", "name": "Disable Me", "role": "viewer"},
    ).json()

    response = client.post(f"/admin/users/{created['id']}/deactivate", headers=admin_headers)
    detail = client.get(f"/admin/users/{created['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert detail.status_code == 200
    assert detail.json()["is_active"] is False
    assert detail.json()["invite_status"] == "disabled"


def test_delete_is_soft_delete_and_distinct_from_deactivate(client, admin_headers):
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "deleteme@example.com", "name": "Delete Me", "role": "viewer"},
    ).json()

    response = client.delete(f"/admin/users/{created['id']}", headers=admin_headers)
    detail = client.get(f"/admin/users/{created['id']}", headers=admin_headers)

    assert response.status_code == 200
    assert detail.status_code == 200
    assert detail.json()["is_active"] is False
    assert detail.json()["invite_status"] == "deleted"


def test_admin_cannot_delete_or_disable_itself(client, admin_headers):
    delete_response = client.delete("/admin/users/dev-admin", headers=admin_headers)
    deactivate_response = client.post("/admin/users/dev-admin/deactivate", headers=admin_headers)

    assert delete_response.status_code == 409
    assert deactivate_response.status_code == 409


def test_cannot_delete_only_active_admin_from_other_admin_token(client):
    from app.core.security import create_access_token

    token = create_access_token("other-admin", claims={"role": "admin", "name": "Other Admin"})
    response = client.delete("/admin/users/dev-admin", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 409
    assert "only active admin" in response.json()["detail"]


def test_audit_log_created_when_admin_creates_user(client, admin_headers):
    client.post(
        "/admin/users",
        headers=admin_headers,
        json={"email": "audit@example.com", "name": "Audit User", "role": "viewer"},
    )
    logs = client.get("/admin/audit", headers=admin_headers)
    assert logs.status_code == 200
    assert any(item["action"] == "admin_create_user" and item["target_id"].startswith("user-audit") for item in logs.json())
