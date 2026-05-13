import json
import logging
import numpy as np
from sentence_transformers import SentenceTransformer
from database.neo4j import get_session
from config import settings

logger = logging.getLogger(__name__)

_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embed_text(text: str) -> list[float]:
    model = get_model()
    return model.encode(text, normalize_embeddings=True).tolist()


def embed_new_reports() -> int:
    with get_session() as session:
        result = session.run(
            "MATCH (r:Report) WHERE r.embedding IS NULL RETURN r.id AS id, r.title AS title, r.description AS description"
        )
        reports = [{"id": rec["id"], "title": rec["title"], "description": rec["description"]} for rec in result]

    if not reports:
        logger.info("Embedder: no new reports to embed")
        return 0

    model = get_model()
    batch_size = settings.embedding_batch_size
    total = 0

    for i in range(0, len(reports), batch_size):
        batch = reports[i: i + batch_size]
        texts = [f"{r['title']} {(r['description'] or '')[:512]}" for r in batch]
        embeddings = model.encode(texts, normalize_embeddings=True)

        with get_session() as session:
            for report, embedding in zip(batch, embeddings):
                emb_list = embedding.tolist()
                session.run(
                    "MATCH (r:Report {id: $id}) SET r.embedding = $embedding",
                    {"id": report["id"], "embedding": emb_list},
                )
        total += len(batch)
        logger.info(f"Embedder: processed {min(i + batch_size, len(reports))}/{len(reports)}")

    logger.info(f"Embedder: embedded {total} reports")
    return total


def get_all_embeddings() -> tuple[list[str], np.ndarray]:
    with get_session() as session:
        result = session.run(
            "MATCH (r:Report) WHERE r.embedding IS NOT NULL RETURN r.id AS id, r.embedding AS embedding"
        )
        rows = [(rec["id"], rec["embedding"]) for rec in result]

    if not rows:
        return [], np.array([])

    ids = [r[0] for r in rows]
    embeddings = np.array([r[1] for r in rows], dtype=np.float32)
    return ids, embeddings
