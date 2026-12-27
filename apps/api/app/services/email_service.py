import logging
import smtplib
from email.message import EmailMessage
from typing import Any, Callable, Dict

from app.core.config import settings
from app.core.logging import mask_email


logger = logging.getLogger("app.services.email")


def is_email_configured() -> bool:
    if settings.email_provider == "resend":
        return bool(settings.resend_api_key and settings.resend_email_from)
    if settings.email_provider == "smtp":
        return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password and settings.email_from)
    return False


def _link_body(name: str, action: str, url: str) -> str:
    return (
        "Hola {0},\n\n"
        "Usa este enlace para {1}:\n\n"
        "{2}\n\n"
        "Si no esperabas este correo, puedes ignorarlo.\n"
    ).format(name, action, url)


# ── Proveedores ──────────────────────────────────────────────────────────────

def _send_resend(kind: str, email: str, subject: str, body: str) -> None:
    try:
        import resend

        resend.api_key = settings.resend_api_key
        resend.Emails.send({"from": settings.resend_email_from, "to": [email], "subject": subject, "text": body})
    except Exception:
        logger.exception("Resend %s email failed for %s", kind, mask_email(email))
        raise RuntimeError("Failed to send email with Resend")


def _send_smtp(kind: str, email: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = email
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except Exception:
        logger.exception("SMTP %s email failed for %s", kind, mask_email(email))
        raise RuntimeError("Failed to send email with SMTP")


PROVIDERS = {"resend": ("Resend", _send_resend), "smtp": ("SMTP", _send_smtp)}


def _send_or_log(kind: str, email: str, subject: str, body: str) -> None:
    if settings.email_provider in PROVIDERS:
        label, send = PROVIDERS[settings.email_provider]
        if not is_email_configured():
            raise RuntimeError("{0} email provider is not configured".format(label))
        send(kind, email, " ".join(subject.split()), body)
        logger.info("%s email sent to %s via %s", kind, mask_email(email), label)
        return

    # Sin proveedor, el enlace solo se escribe en el registro de una maquina local:
    # en cualquier otro lugar seria dejar una llave de la cuenta a la vista.
    if not settings.is_local:
        raise RuntimeError("Email provider is not configured")
    logger.info("%s email (development, not sent) to %s\n%s", kind, email, body)


# ── Correos ──────────────────────────────────────────────────────────────────

def send_invitation_email(email: str, name: str, invite_url: str) -> None:
    _send_or_log(
        "invitation", email, "Invitación a AquaGuardian",
        _link_body(name, "crear tu contraseña y activar tu cuenta", invite_url),
    )


def send_password_reset_email(email: str, name: str, reset_url: str) -> None:
    _send_or_log(
        "password_reset", email, "Restablecer contraseña de AquaGuardian",
        _link_body(name, "restablecer tu contraseña", reset_url),
    )


def send_alert_email(email: str, name: str, pond_name: str, alert: Dict[str, Any]) -> None:
    advice = "\n".join("- {0}".format(text) for text in alert["recommendations"])
    _send_or_log(
        "alert", email, "Alerta en {0}: {1}".format(pond_name, alert["title"]),
        (
            "Hola {0},\n\n"
            "El estanque {1} tiene una lectura fuera de rango.\n\n"
            "{2}\n\n"
            "Qué hacer:\n{3}\n\n"
            "Revisa y resuelve la alerta en {4}\n\n"
            "Puedes apagar estos correos en Configuración, Notificaciones.\n"
        ).format(name, pond_name, alert["message"], advice, settings.frontend_url),
    )


def deliver(send: Callable[..., None], *args: Any) -> None:
    """Para enviar despues de responder: un correo que falla no debe tumbar la peticion."""
    try:
        send(*args)
    except Exception as exc:  # noqa: BLE001
        logger.warning("background email not sent: %s", exc)
