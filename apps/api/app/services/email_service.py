import logging

from app.core.config import settings


logger = logging.getLogger("app.services.email")


def is_email_configured() -> bool:
    if settings.email_provider == "smtp":
        return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password and settings.email_from)
    return settings.email_provider in {"resend", "sendgrid"}


def _send_or_log(kind: str, email: str, name: str, url: str) -> None:
    if settings.environment == "production" and not is_email_configured():
        raise RuntimeError("Email provider is not configured")
    logger.info("%s email for %s <%s>: %s", kind, name, email, url)


def send_invitation_email(email: str, name: str, invite_url: str) -> None:
    _send_or_log("invitation", email, name, invite_url)


def send_password_reset_email(email: str, name: str, reset_url: str) -> None:
    _send_or_log("password_reset", email, name, reset_url)


def send_user_created_notification(email: str, name: str) -> None:
    logger.info("user created notification for %s <%s>", name, email)
