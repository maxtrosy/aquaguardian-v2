import logging as std_logging

from app.core.config import settings


def configure_logging() -> None:
    level = std_logging.DEBUG if settings.environment == "development" else std_logging.INFO
    std_logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def mask_token(token: str) -> str:
    if not token:
        return ""
    if len(token) <= 8:
        return "***"
    return "{0}...{1}".format(token[:4], token[-4:])
