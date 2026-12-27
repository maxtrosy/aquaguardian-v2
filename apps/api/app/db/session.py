from contextlib import contextmanager
from typing import Generator, Iterator, Optional
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


logger = logging.getLogger("app.db.session")
engine = None
SessionLocal = None


def _engine_options(url: str) -> dict:
    if not url.startswith("postgresql"):
        return {}
    return {
        # Neon cierra las conexiones inactivas: se renuevan antes de que pase.
        "pool_recycle": 280,
        "pool_size": 5,
        "max_overflow": 5,
        "connect_args": {"connect_timeout": 10},
    }


if settings.database_enabled:
    try:
        engine = create_engine(settings.database_url, pool_pre_ping=True, **_engine_options(settings.database_url))
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    except Exception:
        logger.exception("Failed to initialize database engine")
        raise


def get_db() -> Generator[Optional[Session], None, None]:
    if SessionLocal is None:
        yield None
        return

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def transaction(db: Session) -> Iterator[Session]:
    """Todo lo que se escribe adentro se guarda junto, o no se guarda nada.

    Los repositorios solo hacen flush; quien decide cuando guardar es el servicio.
    """
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
