import logging as std_logging
import urllib.parse

from app.core.config import settings


def configure_logging() -> None:
    level = getattr(std_logging, settings.log_level, std_logging.INFO)
    std_logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    # Quiet noisy third-party loggers in production
    if settings.environment == "production":
        std_logging.getLogger("sqlalchemy.engine").setLevel(std_logging.WARNING)
        std_logging.getLogger("uvicorn.access").setLevel(std_logging.WARNING)


def mask_token(token: str) -> str:
    if not token:
        return ""
    if len(token) <= 8:
        return "***"
    return "{0}...{1}".format(token[:4], token[-4:])


def mask_secret(value: str, visible: int = 4) -> str:
    """Mask a secret, showing only the first `visible` characters."""
    if not value or len(value) <= visible:
        return "***"
    return value[:visible] + "***"


def mask_database_url(url: str) -> str:
    """Return a safe version of a DATABASE_URL showing only host and dbname."""
    if not url:
        return "<not set>"
    try:
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "unknown"
        path = (parsed.path or "/").lstrip("/") or "unknown"
        return f"{host}/{path}"
    except Exception:
        return "<url-parse-error>"
