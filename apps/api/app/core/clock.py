"""Una sola forma de leer la hora y de escribirla en las respuestas.

La base guarda UTC sin zona. Hacia afuera siempre sale con la "Z": sin ella un
navegador en Colombia la leeria como hora local y mostraria cinco horas de mas.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_naive_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value


def iso(value: Optional[datetime]) -> Optional[str]:
    return to_naive_utc(value).isoformat() + "Z" if value else None


def parse(text: str) -> datetime:
    return to_naive_utc(datetime.fromisoformat(text.replace("Z", "+00:00")))


def ago(**delta) -> datetime:
    return utc_now() - timedelta(**delta)
