from typing import Generator, Optional
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


logger = logging.getLogger("app.db.session")
engine = None
SessionLocal = None

if settings.database_enabled:
    try:
        engine = create_engine(settings.database_url, pool_pre_ping=True)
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
