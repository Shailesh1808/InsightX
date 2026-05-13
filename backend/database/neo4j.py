import time
import logging
from neo4j import GraphDatabase
from config import settings

logger = logging.getLogger(__name__)

_driver = None


def get_driver():
    global _driver
    if _driver is None:
        _driver = _connect_with_retry()
    return _driver


def _connect_with_retry(max_retries: int = 10, delay: int = 5):
    for attempt in range(1, max_retries + 1):
        try:
            driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password),
            )
            driver.verify_connectivity()
            logger.info("[InsightX] Neo4j connected")
            print("[InsightX] Neo4j connected")
            return driver
        except Exception as e:
            if attempt == max_retries:
                raise RuntimeError(f"Neo4j failed after {max_retries} attempts: {e}")
            logger.warning(f"Neo4j not ready (attempt {attempt}/{max_retries}): {e}")
            time.sleep(delay)


def get_session():
    return get_driver().session()


def run_query(query: str, parameters: dict = None):
    with get_session() as session:
        result = session.run(query, parameters or {})
        return [record.data() for record in result]


def init_neo4j():
    driver = get_driver()
    with driver.session() as session:
        session.run(
            "CREATE CONSTRAINT report_cve_id IF NOT EXISTS "
            "FOR (r:Report) REQUIRE r.cve_id IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT tag_name IF NOT EXISTS "
            "FOR (t:Tag) REQUIRE t.name IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT source_name IF NOT EXISTS "
            "FOR (s:Source) REQUIRE s.name IS UNIQUE"
        )
        try:
            session.run(
                "CREATE VECTOR INDEX report_embeddings IF NOT EXISTS "
                "FOR (r:Report) ON (r.embedding) "
                "OPTIONS {indexConfig: {"
                "`vector.dimensions`: 384, "
                "`vector.similarity_function`: 'cosine'"
                "}}"
            )
        except Exception as e:
            logger.warning(f"Vector index creation warning (may already exist): {e}")
    logger.info("[InsightX] Neo4j constraints and indexes initialized")


def close_driver():
    global _driver
    if _driver:
        _driver.close()
        _driver = None
