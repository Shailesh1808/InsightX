import uuid
import logging
from datetime import datetime, timezone
from database.neo4j import get_session
from ingestion.sources.nvd import ReportRecord

logger = logging.getLogger(__name__)


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def deduplicate_and_store(records: list[ReportRecord]) -> tuple[int, int, int]:
    new_count = 0
    updated_count = 0
    skipped_count = 0

    with get_session() as session:
        for record in records:
            existing = session.run(
                "MATCH (r:Report {cve_id: $cve_id}) RETURN r.last_modified_at AS lm, r.id AS rid",
                {"cve_id": record.cve_id},
            ).single()

            if existing:
                existing_lm = existing["lm"]
                record_lm = _to_utc(record.last_modified_at)

                if existing_lm:
                    try:
                        if isinstance(existing_lm, str):
                            ex_dt = datetime.fromisoformat(existing_lm)
                        else:
                            ex_dt = existing_lm.to_native().replace(tzinfo=timezone.utc)
                        if record_lm <= _to_utc(ex_dt):
                            skipped_count += 1
                            continue
                    except Exception:
                        pass

                session.run(
                    """
                    MATCH (r:Report {cve_id: $cve_id})
                    SET r.title = $title,
                        r.description = $description,
                        r.last_modified_at = $last_modified_at,
                        r.cvss_score = $cvss_score,
                        r.cvss_version = $cvss_version,
                        r.severity = $severity,
                        r.affected_systems = $affected_systems,
                        r.references = $references
                    """,
                    {
                        "cve_id": record.cve_id,
                        "title": record.title,
                        "description": record.description,
                        "last_modified_at": _to_utc(record.last_modified_at).isoformat(),
                        "cvss_score": record.cvss_score,
                        "cvss_version": record.cvss_version,
                        "severity": record.severity,
                        "affected_systems": record.affected_systems,
                        "references": record.references,
                    },
                )
                updated_count += 1
            else:
                report_id = str(uuid.uuid4())
                session.run(
                    """
                    CREATE (r:Report {
                        id: $id,
                        cve_id: $cve_id,
                        title: $title,
                        description: $description,
                        published_at: $published_at,
                        last_modified_at: $last_modified_at,
                        cvss_score: $cvss_score,
                        cvss_version: $cvss_version,
                        severity: $severity,
                        affected_systems: $affected_systems,
                        source_name: $source_name,
                        source_url: $source_url,
                        references: $references
                    })
                    """,
                    {
                        "id": report_id,
                        "cve_id": record.cve_id,
                        "title": record.title,
                        "description": record.description,
                        "published_at": _to_utc(record.published_at).isoformat(),
                        "last_modified_at": _to_utc(record.last_modified_at).isoformat(),
                        "cvss_score": record.cvss_score,
                        "cvss_version": record.cvss_version,
                        "severity": record.severity,
                        "affected_systems": record.affected_systems,
                        "source_name": record.source_name,
                        "source_url": record.source_url,
                        "references": record.references,
                    },
                )

                session.run(
                    "MERGE (s:Source {name: $name}) SET s.url = $url",
                    {"name": record.source_name, "url": record.source_url},
                )

                new_count += 1

            for tag_name in getattr(record, "extra_tags", []):
                session.run(
                    "MERGE (t:Tag {name: $name}) SET t.is_auto = false",
                    {"name": tag_name},
                )
                session.run(
                    """
                    MATCH (r:Report {cve_id: $cve_id})
                    MATCH (t:Tag {name: $tag})
                    MERGE (r)-[:HAS_TAG]->(t)
                    """,
                    {"cve_id": record.cve_id, "tag": tag_name},
                )

    return new_count, updated_count, skipped_count
