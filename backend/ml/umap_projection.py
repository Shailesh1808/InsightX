import logging
import numpy as np
from database.neo4j import get_session

logger = logging.getLogger(__name__)


def compute_umap(ids: list[str], embeddings: np.ndarray) -> None:
    if len(ids) < 5:
        logger.info("UMAP: too few points, skipping")
        for i, rid in enumerate(ids):
            with get_session() as session:
                session.run(
                    "MATCH (r:Report {id: $id}) SET r.umap_x = $x, r.umap_y = $y",
                    {"id": rid, "x": float(i), "y": 0.0},
                )
        return

    try:
        from umap import UMAP
        reducer = UMAP(
            n_components=2,
            n_neighbors=min(15, len(ids) - 1),
            min_dist=0.1,
            random_state=42,
        )
        coords = reducer.fit_transform(embeddings)
    except Exception as e:
        logger.error(f"UMAP failed: {e}")
        coords = np.zeros((len(ids), 2))

    with get_session() as session:
        for rid, (x, y) in zip(ids, coords):
            session.run(
                "MATCH (r:Report {id: $id}) SET r.umap_x = $x, r.umap_y = $y",
                {"id": rid, "x": float(x), "y": float(y)},
            )

    logger.info(f"UMAP: projected {len(ids)} reports to 2D")


def build_similarity_edges(ids: list[str], embeddings: np.ndarray) -> None:
    if len(ids) < 2:
        return

    try:
        from sklearn.metrics.pairwise import cosine_similarity
        sim_matrix = cosine_similarity(embeddings)
    except Exception as e:
        logger.error(f"Similarity computation failed: {e}")
        return

    with get_session() as session:
        for i, source_id in enumerate(ids):
            sims = sim_matrix[i]
            top_indices = np.argsort(sims)[::-1][1:6]
            for j in top_indices:
                score = float(sims[j])
                if score < 0.75:
                    continue
                target_id = ids[j]
                session.run(
                    """
                    MATCH (r1:Report {id: $src}), (r2:Report {id: $tgt})
                    MERGE (r1)-[:SIMILAR_TO {score: $score}]->(r2)
                    """,
                    {"src": source_id, "tgt": target_id, "score": score},
                )

    logger.info(f"UMAP: built similarity edges for {len(ids)} reports")
