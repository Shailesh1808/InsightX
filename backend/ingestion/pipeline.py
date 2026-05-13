import uuid
import json
import logging
from datetime import datetime, timezone
from database.neo4j import get_session
from ingestion.sources import nvd, cisa, msrc, redhat, ubuntu
from ingestion.parser import parse
from ingestion.deduplicator import deduplicate_and_store
from ml.embedder import embed_new_reports, get_all_embeddings
from ml.clusterer import cluster_reports
from ml.topic_model import build_topic_model
from ml.umap_projection import compute_umap, build_similarity_edges
from claude.summarizer import summarize_new_reports

logger = logging.getLogger(__name__)


def _create_pipeline_run(run_type: str, scheduled_for: datetime) -> str:
    run_id = str(uuid.uuid4())
    with get_session() as session:
        session.run(
            """
            CREATE (p:PipelineRun {
                id: $id, run_type: $run_type, scheduled_for: $scheduled_for,
                started_at: $started_at, status: 'running',
                reports_fetched: 0, new_reports: 0, clusters_found: 0
            })
            """,
            {
                "id": run_id,
                "run_type": run_type,
                "scheduled_for": scheduled_for.isoformat(),
                "started_at": datetime.now(timezone.utc).isoformat(),
            },
        )
    return run_id


def _update_pipeline_run(run_id: str, status: str, **kwargs):
    props = {k: v for k, v in kwargs.items()}
    props["status"] = status
    props["finished_at"] = datetime.now(timezone.utc).isoformat()
    set_clause = ", ".join(f"p.{k} = ${k}" for k in props)
    with get_session() as session:
        session.run(
            f"MATCH (p:PipelineRun {{id: $run_id}}) SET {set_clause}",
            {"run_id": run_id, **props},
        )


def run_pipeline(run_type: str = "scheduled", scheduled_for: datetime = None) -> dict:
    if scheduled_for is None:
        scheduled_for = datetime.now(timezone.utc)

    run_id = _create_pipeline_run(run_type, scheduled_for)
    errors = []
    logger.info(f"[Pipeline] Starting {run_type} run {run_id}")

    try:
        # Step 1: Fetch all sources
        logger.info("[Pipeline] Step 1: Fetching sources")
        with get_session() as session:
            existing_count = session.run("MATCH (r:Report) RETURN count(r) AS cnt").single()["cnt"]
        is_first_run = existing_count == 0

        all_records = []

        try:
            nvd_records = nvd.fetch(is_first_run=is_first_run)
            all_records.extend(nvd_records)
        except Exception as e:
            logger.error(f"[Pipeline] NVD fetch failed: {e}")
            errors.append(f"NVD: {str(e)}")
            nvd_records = []

        try:
            cisa_records = cisa.fetch(nvd_records=nvd_records)
            all_records.extend(cisa_records)
        except Exception as e:
            logger.error(f"[Pipeline] CISA fetch failed: {e}")
            errors.append(f"CISA: {str(e)}")

        try:
            msrc_records = msrc.fetch()
            all_records.extend(msrc_records)
        except Exception as e:
            logger.error(f"[Pipeline] MSRC fetch failed: {e}")
            errors.append(f"MSRC: {str(e)}")

        try:
            rh_records = redhat.fetch(is_first_run=is_first_run)
            all_records.extend(rh_records)
        except Exception as e:
            logger.error(f"[Pipeline] RedHat fetch failed: {e}")
            errors.append(f"RedHat: {str(e)}")

        try:
            ub_records = ubuntu.fetch()
            all_records.extend(ub_records)
        except Exception as e:
            logger.error(f"[Pipeline] Ubuntu fetch failed: {e}")
            errors.append(f"Ubuntu: {str(e)}")

        parsed = parse(all_records)
        new_count, updated_count, skipped_count = deduplicate_and_store(parsed)
        total_fetched = len(parsed)
        logger.info(
            f"[Pipeline] Fetched {total_fetched} total, {new_count} new, "
            f"{updated_count} updated, {skipped_count} skipped"
        )

        # Step 2: Embed new reports
        logger.info("[Pipeline] Step 2: Embedding new reports")
        try:
            embed_new_reports()
        except Exception as e:
            logger.error(f"[Pipeline] Embedding failed: {e}")
            errors.append(f"Embedding: {str(e)}")

        # Step 3: Cluster
        logger.info("[Pipeline] Step 3: Clustering")
        ids, embeddings = get_all_embeddings()
        label_map = {}
        clusters_found = 0
        if len(ids) >= 5:
            try:
                label_map = cluster_reports(ids, embeddings)
                clusters_found = len(set(label_map.values()))
            except Exception as e:
                logger.error(f"[Pipeline] Clustering failed: {e}")
                errors.append(f"Clustering: {str(e)}")

        # Step 4: Topic model
        logger.info("[Pipeline] Step 4: Topic modelling")
        try:
            clusters_created = build_topic_model(label_map)
            clusters_found = max(clusters_found, clusters_created)
        except Exception as e:
            logger.error(f"[Pipeline] Topic modelling failed: {e}")
            errors.append(f"TopicModel: {str(e)}")

        # Step 5: UMAP
        logger.info("[Pipeline] Step 5: UMAP projection")
        if ids:
            try:
                compute_umap(ids, embeddings)
            except Exception as e:
                logger.error(f"[Pipeline] UMAP failed: {e}")
                errors.append(f"UMAP: {str(e)}")

        # Step 6: Similarity edges
        logger.info("[Pipeline] Step 6: Building graph relationships")
        if ids:
            try:
                build_similarity_edges(ids, embeddings)
            except Exception as e:
                logger.error(f"[Pipeline] Similarity edges failed: {e}")
                errors.append(f"SimilarityEdges: {str(e)}")

        # Step 7: Summarize
        logger.info("[Pipeline] Step 7: Claude summarization")
        try:
            summarize_new_reports()
        except Exception as e:
            logger.error(f"[Pipeline] Summarization failed: {e}")
            errors.append(f"Summarization: {str(e)}")

        _update_pipeline_run(
            run_id,
            "success",
            reports_fetched=total_fetched,
            new_reports=new_count,
            clusters_found=clusters_found,
            error_message=json.dumps(errors) if errors else "",
        )
        logger.info(f"[Pipeline] Run {run_id} complete — {new_count} new reports, {clusters_found} clusters")
        return {"run_id": run_id, "status": "success", "new_reports": new_count}

    except Exception as e:
        error_msg = str(e)
        errors.append(f"Fatal: {error_msg}")
        logger.error(f"[Pipeline] Fatal error in run {run_id}: {e}")
        _update_pipeline_run(run_id, "failed", error_message=json.dumps(errors))
        return {"run_id": run_id, "status": "failed", "error": error_msg}
