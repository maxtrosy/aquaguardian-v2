"""Cuentas, sesiones y contrasenas contra una base de datos."""

import pytest

from app.models.audit_log import AuditLog
from app.models.user import User
from app.services import admin_service
from tests.dbkit import PASSWORD


@pytest.fixture
def mail(monkeypatch):
    """Captura los enlaces que se habrian enviado por correo."""
    sent = []
    for name in ("send_invitation_email", "send_password_reset_email"):
        monkeypatch.setattr(admin_service.email_service, name,
                            lambda email, _name, url: sent.append((email, url.split("token=")[1])))
    return sent


def login(api, user, password=PASSWORD):
    return api.post("/auth/login", json={"email": f"{user}@example.com", "password": password})


def invite(api, email="nueva@example.com", role="viewer"):
    response = api.post("/admin/users", "admin", json={"email": email, "name": "Nueva", "role": role})
    assert response.status_code == 200, response.text
    return response.json()


# ── Una cuenta desactivada pierde el acceso ──────────────────────────────────

def test_deactivated_user_loses_access_with_the_session_open(api):
    session = api.headers("duena")
    assert api.post("/admin/users/duena/deactivate", "admin").status_code == 200
    assert api.get("/ponds", headers=session).status_code == 401
    assert login(api, "duena").status_code == 403


def test_deactivated_user_cannot_turn_the_account_back_on(api):
    session = api.headers("duena")
    api.post("/admin/users/duena/deactivate", "admin")
    api.post("/auth/change-password", headers=session, json={"current_password": PASSWORD, "new_password": "otra-clave-2"})
    assert login(api, "duena", "otra-clave-2").status_code != 200
    assert login(api, "duena").status_code != 200


@pytest.mark.parametrize("action", ["deactivate", "delete"])
def test_forgot_password_does_not_revive_a_closed_account(api, mail, action):
    api.post("/auth/forgot-password", json={"email": "duena@example.com"})
    if action == "delete":
        assert api.delete("/admin/users/duena", "admin").status_code == 200
    else:
        assert api.post("/admin/users/duena/deactivate", "admin").status_code == 200
    api.post("/auth/forgot-password", json={"email": "duena@example.com"})
    for _email, token in mail:
        api.post("/auth/reset-password", json={"token": token, "password": "otra-clave-2"})
    assert login(api, "duena", "otra-clave-2").status_code != 200


def test_role_change_applies_to_the_open_session(api):
    session = api.headers("tecnico")
    assert api.post("/ponds", headers=session, json={"pond_id": "uno"}).status_code == 200
    api.patch("/admin/users/tecnico", "admin", json={"role": "viewer"})
    assert api.post("/ponds", headers=session, json={"pond_id": "dos"}).status_code == 403


def test_unknown_user_in_a_valid_token_is_rejected(api):
    from app.core.security import create_access_token

    token = create_access_token("fantasma", claims={"role": "admin"})
    assert api.get("/admin/users", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_database_mode_never_accepts_anonymous_requests(api):
    assert api.get("/ponds").status_code == 401
    assert api.get("/ponds", headers={"Authorization": "Bearer dev-token-dev-admin"}).status_code == 401


# ── Contrasenas ──────────────────────────────────────────────────────────────

def test_changing_the_password_closes_the_other_sessions(api, monkeypatch):
    from app.core import clock

    session = api.headers("duena")
    real = clock.utc_now
    monkeypatch.setattr(clock, "utc_now", lambda: real() + clock.timedelta(seconds=5))
    response = api.post("/auth/change-password", headers=session,
                        json={"current_password": PASSWORD, "new_password": "otra-clave-2"})
    assert response.status_code == 200
    assert api.get("/ponds", headers=session).status_code == 401
    fresh = response.json()["auth"]["access_token"]
    assert api.get("/ponds", headers={"Authorization": f"Bearer {fresh}"}).status_code == 200


def test_reset_link_works_once_and_cancels_the_previous_ones(api, mail):
    for _ in range(2):
        api.post("/auth/forgot-password", json={"email": "duena@example.com"})
    old, new = [token for _, token in mail]
    assert api.post("/auth/reset-password", json={"token": old, "password": "otra-clave-2"}).status_code == 400
    assert api.post("/auth/reset-password", json={"token": new, "password": "otra-clave-2"}).status_code == 200
    assert api.post("/auth/reset-password", json={"token": new, "password": "otra-clave-3"}).status_code == 400
    assert login(api, "duena", "otra-clave-2").status_code == 200


def test_password_with_spaces_works_as_typed(api, mail):
    invite(api)
    assert api.post("/auth/accept-invite", json={"token": mail[0][1], "password": " con espacios "}).status_code == 200
    assert login(api, "nueva", " con espacios ").status_code == 200


@pytest.mark.parametrize("password", ["corta", "x" * 80])
def test_password_length_is_checked_by_the_server(api, mail, password):
    invite(api)
    assert api.post("/auth/accept-invite", json={"token": mail[0][1], "password": password}).status_code == 422


def test_forgot_password_answers_the_same_when_the_mail_fails(api, monkeypatch):
    def fail(*_):
        raise RuntimeError("Failed to send email with Resend")

    monkeypatch.setattr(admin_service.email_service, "send_password_reset_email", fail)
    known = api.post("/auth/forgot-password", json={"email": "duena@example.com"})
    unknown = api.post("/auth/forgot-password", json={"email": "nadie@example.com"})
    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json()) == (200, {"ok": True})


def test_forgot_password_does_not_change_the_account(api, mail):
    api.post("/auth/forgot-password", json={"email": "duena@example.com"})
    assert api.get("/admin/users/duena", "admin").json()["invite_status"] == "active"


# ── Administracion ───────────────────────────────────────────────────────────

def test_pending_invitation_has_no_working_password(api, mail):
    user_id = invite(api, role="admin")["id"]
    activated = api.post(f"/admin/users/{user_id}/activate", "admin")
    assert activated.status_code == 409
    assert login(api, "nueva", "pending-invite").status_code == 401


def test_failed_invitation_leaves_nothing_behind(api, monkeypatch):
    def fail(*_):
        raise RuntimeError("Failed to send email with Resend")

    payload = {"email": "nueva@example.com", "name": "Nueva", "role": "viewer"}
    with monkeypatch.context() as patch:
        patch.setattr(admin_service.email_service, "send_invitation_email", fail)
        assert api.post("/admin/users", "admin", json=payload).status_code == 503
    assert api.rows(User, email="nueva@example.com") == 0
    assert api.post("/admin/users", "admin", json=payload).status_code == 200


def test_email_already_in_use_is_a_conflict(api):
    assert api.patch("/admin/users/duena", "admin", json={"email": "otra@example.com"}).status_code == 409


def test_last_admin_cannot_be_demoted(api):
    assert api.patch("/admin/users/admin", "admin", json={"role": "viewer"}).status_code == 409


def test_assignment_role_must_exist(api):
    response = api.post("/admin/users/otra/pond-assignments", "admin", json={"pond_id": "norte", "role": "rey"})
    assert response.status_code == 422


def test_user_list_does_not_query_per_user(api, mail):
    for i in range(8):
        invite(api, f"u{i}@example.com")
    headers = api.headers("admin")  # esta consulta es de la prueba, no de la API
    api.statements.clear()
    users = api.get("/admin/users", headers=headers).json()
    assert len(users) == 13
    tecnico = next(u for u in users if u["id"] == "tecnico")
    assert [p["pond_id"] for p in tecnico["pond_assignments"]] == ["norte"]
    assert len(api.statements) <= 4, len(api.statements)


def test_audit_is_saved_with_the_change(api):
    api.post("/admin/users/duena/deactivate", "admin")
    assert api.rows(AuditLog, action="admin_deactivate_user", target_id="duena") == 1


# ── Registro e inicio de sesion ──────────────────────────────────────────────

def test_registration_creates_a_real_owner_account(api):
    payload = {"name": "Ana", "email": "ana@example.com", "password": "clave-de-ana"}
    created = api.post("/auth/register", json=payload)
    assert created.status_code == 201, created.text
    session = {"Authorization": "Bearer " + created.json()["auth"]["access_token"]}
    assert created.json()["user"]["role"] == "owner"
    assert api.get("/ponds", headers=session).json() == []
    assert api.post("/ponds", headers=session, json={"pond_id": "de-ana"}).status_code == 200
    assert login(api, "ana", "clave-de-ana").status_code == 200
    assert api.post("/auth/register", json=payload).status_code == 409


def test_registration_cannot_choose_a_role(api):
    created = api.post("/auth/register", json={
        "name": "Ana", "email": "ana@example.com", "password": "clave-de-ana", "role": "admin",
    })
    assert created.json()["user"]["role"] == "owner"


def test_registration_can_be_closed(api, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "allow_self_registration", False)
    payload = {"name": "Ana", "email": "ana@example.com", "password": "clave-de-ana"}
    assert api.post("/auth/register", json=payload).status_code == 403


def test_login_slows_down_guessing(api):
    codes = [login(api, "duena", f"mala-{i}").status_code for i in range(12)]
    assert codes[0] == 401
    assert codes[-1] == 429
    blocked = login(api, "duena")
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert login(api, "otra").status_code == 200, "el bloqueo es solo para esa cuenta"
