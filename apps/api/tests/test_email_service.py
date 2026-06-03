import sys
import types

import pytest

from app.services import email_service


class FakeEmails:
    calls = []
    should_fail = False

    @classmethod
    def send(cls, payload):
        cls.calls.append(payload)
        if cls.should_fail:
            raise RuntimeError("resend failed")
        return {"id": "email-test-id"}


def install_fake_resend(monkeypatch):
    fake = types.SimpleNamespace(api_key="", Emails=FakeEmails)
    FakeEmails.calls = []
    FakeEmails.should_fail = False
    monkeypatch.setitem(sys.modules, "resend", fake)
    return fake


def configure_resend(monkeypatch):
    import app.services.email_service as email_mod
    monkeypatch.setattr(email_mod.settings, "email_provider", "resend")
    monkeypatch.setattr(email_mod.settings, "resend_api_key", "test-api-key")
    monkeypatch.setattr(email_mod.settings, "resend_email_from", "AquaGuardian <noreply@example.com>")


def test_resend_provider_calls_resend_emails_send(monkeypatch):
    fake = install_fake_resend(monkeypatch)
    configure_resend(monkeypatch)

    email_service.send_invitation_email("user@example.com", "User", "https://example.com/invite")

    assert fake.api_key == "test-api-key"
    assert FakeEmails.calls
    payload = FakeEmails.calls[0]
    assert payload["from"] == "AquaGuardian <noreply@example.com>"
    assert payload["to"] == ["user@example.com"]
    assert "https://example.com/invite" in payload["text"]


def test_resend_failure_is_propagated(monkeypatch):
    install_fake_resend(monkeypatch)
    configure_resend(monkeypatch)
    FakeEmails.should_fail = True

    with pytest.raises(RuntimeError, match="Failed to send email with Resend"):
        email_service.send_password_reset_email("user@example.com", "User", "https://example.com/reset")
