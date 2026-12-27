"""Limites de intentos, en memoria.

Cada proceso lleva su cuenta y se borra al reiniciar. Alcanza para el despliegue
actual, que corre un solo proceso; con varios haria falta guardarla aparte.
"""

import math
import threading
import time
from collections import deque
from typing import Deque, Dict

from fastapi import HTTPException, Request

from app.core.config import settings


class RateLimiter:
    def __init__(self, limit: int, window_seconds: int, max_keys: int = 10_000) -> None:
        self.limit = limit
        self.window = window_seconds
        self.max_keys = max_keys
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> Deque[float]:
        hits = self._hits.get(key, deque())
        while hits and hits[0] <= now - self.window:
            hits.popleft()
        return hits

    def retry_after(self, key: str) -> int:
        """Segundos que faltan para poder intentar otra vez. Cero si ya se puede."""
        now = time.monotonic()
        with self._lock:
            hits = self._recent(key, now)
            if len(hits) < self.limit:
                return 0
            return max(1, math.ceil(hits[0] + self.window - now))

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._recent(key, now)
            hits.append(now)
            self._hits[key] = hits
            if len(self._hits) > self.max_keys:
                self._prune(now)

    def _prune(self, now: float) -> None:
        for key in [k for k in self._hits if not self._recent(k, now)]:
            del self._hits[key]
        while len(self._hits) > self.max_keys:
            del self._hits[next(iter(self._hits))]

    def clear(self, key: str = None) -> None:
        with self._lock:
            if key is None:
                self._hits.clear()
            else:
                self._hits.pop(key, None)

    def check(self, key: str) -> None:
        wait = self.retry_after(key)
        if wait:
            raise HTTPException(
                status_code=429,
                detail="Too many attempts. Try again later",
                headers={"Retry-After": str(wait)},
            )

    def spend(self, key: str) -> None:
        self.check(key)
        self.hit(key)

    def allow(self, key: str) -> bool:
        """Como spend, para cuando pasarse del limite solo significa no hacer algo."""
        if self.retry_after(key):
            return False
        self.hit(key)
        return True


# Fallos de inicio de sesion: por persona y equipo, y un tope por cuenta.
login_by_client = RateLimiter(limit=8, window_seconds=5 * 60)
login_by_account = RateLimiter(limit=100, window_seconds=15 * 60)
registration_by_client = RateLimiter(limit=10, window_seconds=60 * 60)
reset_by_client = RateLimiter(limit=20, window_seconds=60 * 60)
reset_by_account = RateLimiter(limit=3, window_seconds=15 * 60)
# Correos que un administrador puede disparar (invitaciones y restablecimientos).
emails_by_actor = RateLimiter(limit=30, window_seconds=60 * 60)
alert_emails_by_pond = RateLimiter(limit=6, window_seconds=60 * 60)
# Claves de sensor equivocadas, para que nadie las adivine.
bad_device_keys_by_client = RateLimiter(limit=20, window_seconds=5 * 60)
# Envios de un mismo sensor: un nodo danado no puede ocupar toda la API.
uploads_by_device = RateLimiter(limit=120, window_seconds=60)

ALL_LIMITERS = (
    login_by_client, login_by_account, registration_by_client,
    reset_by_client, reset_by_account, emails_by_actor, alert_emails_by_pond,
    bad_device_keys_by_client, uploads_by_device,
)


def client_ip(request: Request) -> str:
    """IP de quien llama. Detras de un proxy viene en la cabecera configurada."""
    forwarded = request.headers.get(settings.client_ip_header, "") if settings.client_ip_header else ""
    return forwarded.strip() or (request.client.host if request.client else "unknown")


def reset_all() -> None:
    for limiter in ALL_LIMITERS:
        limiter.clear()
