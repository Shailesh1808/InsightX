import time
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config import settings

logger = logging.getLogger(__name__)

engine = None
SessionLocal = None


class Base(DeclarativeBase):
    pass


def get_engine():
    global engine
    if engine is None:
        engine = _connect_with_retry()
    return engine


def _connect_with_retry(max_retries: int = 10, delay: int = 5):
    for attempt in range(1, max_retries + 1):
        try:
            e = create_engine(settings.postgres_url, pool_pre_ping=True)
            with e.connect() as conn:
                conn.execute(__import__("sqlalchemy").text("SELECT 1"))
            logger.info("[InsightX] PostgreSQL connected")
            print("[InsightX] PostgreSQL connected")
            return e
        except Exception as ex:
            if attempt == max_retries:
                raise RuntimeError(f"PostgreSQL failed after {max_retries} attempts: {ex}")
            logger.warning(f"PostgreSQL not ready (attempt {attempt}/{max_retries}): {ex}")
            time.sleep(delay)


def get_session_factory():
    global SessionLocal
    if SessionLocal is None:
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return SessionLocal


def get_db():
    SessionFactory = get_session_factory()
    db = SessionFactory()
    try:
        yield db
    finally:
        db.close()
