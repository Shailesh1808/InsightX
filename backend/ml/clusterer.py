import logging
import numpy as np
from database.neo4j import get_session

logger = logging.getLogger(__name__)


def cluster_reports(ids: list[str], embeddings: np.ndarray) -> dict[str, int]:
    if len(ids) < 5:
        logger.info("Clusterer: too few reports, assigning all to cluster 0")
        return {rid: 0 for rid in ids}

    try:
        from sklearn.cluster import HDBSCAN
        clusterer = HDBSCAN(
            min_cluster_size=5,
            min_samples=3,
            metric="euclidean",
            cluster_selection_method="eom",
        )
        labels = clusterer.fit_predict(embeddings)
        n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
        logger.info(f"Clusterer: HDBSCAN found {n_clusters} clusters")
    except Exception as e:
        logger.error(f"Clusterer: HDBSCAN failed: {e}")
        n_clusters = 0
        labels = np.full(len(ids), -1)

    if n_clusters < 3:
        logger.info("Clusterer: falling back to KMeans(n_clusters=8)")
        from sklearn.cluster import KMeans
        n = min(8, len(ids))
        km = KMeans(n_clusters=n, random_state=42, n_init=10)
        labels = km.fit_predict(embeddings)
        n_clusters = n

    label_map = {rid: int(label) for rid, label in zip(ids, labels)}

    with get_session() as session:
        for rid, label in label_map.items():
            session.run(
                "MATCH (r:Report {id: $id}) SET r.cluster_id = $cluster_id",
                {"id": rid, "cluster_id": str(label)},
            )

    logger.info(f"Clusterer: assigned clusters to {len(ids)} reports")
    return label_map
