import logging
from database.postgres import Base, get_engine
from database.models import User, UserTagPreference  # noqa: F401 — registers models

logger = logging.getLogger(__name__)


def init_postgres():
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    logger.info("[InsightX] PostgreSQL tables initialized")
