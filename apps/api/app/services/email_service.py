import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings


logger = logging.getLogger("app.services.email")


def is_email_configured() -> bool:
    if settings.email_provider == "resend":
        return bool(settings.resend_api_key and settings.resend_email_from)
    if settings.email_provider == "smtp":
        return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password and settings.email_from)
    return settings.email_provider == "sendgrid"


def _subject(kind: str) -> str:
    if kind == "invitation":
        return "Invitacion a AquaGuardian"
    if kind == "password_reset":
        return "Restablecer contrasena de AquaGuardian"
    return "AquaGuardian"


def _body(kind: str, name: str, url: str) -> str:
    if kind == "invitation":
        action = "crear tu contrasena y activar tu cuenta"
    elif kind == "password_reset":
        action = "restablecer tu contrasena"
    else:
        action = "continuar"
    return (
        "Hola {0},\n\n"
        "Usa este enlace para {1}:\n\n"
        "{2}\n\n"
        "Si no esperabas este correo, puedes ignorarlo.\n"
    ).format(name, action, url)


def _send_resend(kind: str, email: str, name: str, url: str) -> None:
    logger.info("Sending %s email via Resend to %s", kind, email)
    try:
        import resend

        resend.api_key = settings.resend_api_key
        response = resend.Emails.send(
            {
                "from": settings.resend_email_from,
                "to": [email],
                "subject": _subject(kind),
                "text": _body(kind, name, url),
            }
        )
        logger.info("Resend %s email accepted for %s response=%s", kind, email, response)
    except Exception:
        logger.exception("Resend %s email failed for %s", kind, email)
        raise RuntimeError("Failed to send email with Resend")


def _send_smtp(kind: str, email: str, name: str, url: str) -> None:
    logger.info("Sending %s email via SMTP to %s", kind, email)
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = email
    message["Subject"] = _subject(kind)
    message.set_content(_body(kind, name, url))
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
        logger.info("SMTP %s email sent to %s", kind, email)
    except Exception:
        logger.exception("SMTP %s email failed for %s", kind, email)
        raise RuntimeError("Failed to send email with SMTP")


def _send_or_log(kind: str, email: str, name: str, url: str) -> None:
    if settings.email_provider == "resend":
        if not is_email_configured():
            raise RuntimeError("Resend email provider is not configured")
        _send_resend(kind, email, name, url)
        return

    if settings.email_provider == "smtp":
        if not is_email_configured():
            raise RuntimeError("SMTP email provider is not configured")
        _send_smtp(kind, email, name, url)
        return

    if settings.environment == "production":
        raise RuntimeError("Email provider is not configured")

    logger.info("%s email development link for %s <%s>: %s", kind, name, email, url)


def send_invitation_email(email: str, name: str, invite_url: str) -> None:
    _send_or_log("invitation", email, name, invite_url)


def send_password_reset_email(email: str, name: str, reset_url: str) -> None:
    _send_or_log("password_reset", email, name, reset_url)


def send_user_created_notification(email: str, name: str) -> None:
    logger.info("user created notification for %s <%s>", name, email)
