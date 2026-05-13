import ast
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from database.neo4j import get_session
from api.middleware import get_current_user
from api.schemas import ReportListResponse, ReportDetail, ReportSummary, SummaryOut, ClusterOut, parse_summary

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _neo4j_to_report_summary(r: dict, tags: list) -> ReportSummary:
    return ReportSummary(
        id=r.get("id", ""),
        cve_id=r.get("cve_id", ""),
        title=r.get("title", ""),
        published_at=str(r.get("published_at", "")),
        cvss_score=float(r.get("cvss_score", 0)),
        severity=r.get("severity", ""),
        affected_systems=list(r.get("affected_systems", [])),
        source_name=r.get("source_name", ""),
        tags=tags,
        has_summary=bool(r.get("summary")),
    )


@router.get("", response_model=ReportListResponse)
def list_reports(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    severity: Optional[str] = None,
    source: Optional[str] = None,
    tags: Optional[str] = None,
    search: Optional[str] = None,
    _user: dict = Depends(get_current_user),
):
    skip = (page - 1) * per_page
    filters = []
    params: dict = {"skip": skip, "limit": per_page}

    if severity:
        filters.append("r.severity = $severity")
        params["severity"] = severity.upper()
    if source:
        filters.append("r.source_name = $source")
        params["source"] = source
    if search:
        filters.append("(toLower(r.title) CONTAINS toLower($search) OR toLower(r.description) CONTAINS toLower($search))")
        params["search"] = search

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    tag_filter = ""
    if tag_list:
        params["tag_list"] = tag_list
        tag_filter = "WITH r WHERE any(t IN tags WHERE t IN $tag_list)"

    where_clause = "WHERE " + " AND ".join(filters) if filters else ""

    count_query = f"""
        MATCH (r:Report)
        OPTIONAL MATCH (r)-[:HAS_TAG]->(t:Tag)
        WITH r, collect(t.name) AS tags
        {where_clause}
        {tag_filter}
        RETURN count(r) AS total
    """
    data_query = f"""
        MATCH (r:Report)
        OPTIONAL MATCH (r)-[:HAS_TAG]->(t:Tag)
        WITH r, collect(t.name) AS tags
        {where_clause}
        {tag_filter}
        RETURN r, tags
        ORDER BY r.published_at DESC
        SKIP $skip LIMIT $limit
    """

    with get_session() as session:
        total_result = session.run(count_query, params).single()
        total = total_result["total"] if total_result else 0

        results = session.run(data_query, params)
        reports = [
            _neo4j_to_report_summary(dict(rec["r"]), list(rec["tags"]))
            for rec in results
        ]

    return ReportListResponse(
        reports=reports,
        total=total,
        page=page,
        pages=max(1, (total + per_page - 1) // per_page),
    )


@router.get("/{cve_id}", response_model=ReportDetail)
def get_report(cve_id: str, _user: dict = Depends(get_current_user)):
    with get_session() as session:
        result = session.run(
            """
            MATCH (r:Report {cve_id: $cve_id})
            OPTIONAL MATCH (r)-[:HAS_TAG]->(t:Tag)
            OPTIONAL MATCH (r)-[:BELONGS_TO]->(c:Cluster)
            WITH r, collect(DISTINCT t.name) AS tags, c
            OPTIONAL MATCH (r)-[:SIMILAR_TO]->(sim:Report)
            OPTIONAL MATCH (sim)-[:HAS_TAG]->(st:Tag)
            WITH r, tags, c, sim, collect(DISTINCT st.name) AS sim_tags
            WITH r, tags, c,
                 collect(CASE WHEN sim IS NOT NULL THEN {report: sim, tags: sim_tags} ELSE null END) AS all_similar
            RETURN r, tags, c, [x IN all_similar WHERE x IS NOT NULL] AS similar_raw
            """,
            {"cve_id": cve_id},
        ).single()

    if not result:
        raise HTTPException(status_code=404, detail="Report not found")

    r = dict(result["r"])
    tags = list(result["tags"])
    c = result["c"]
    similar_raw = result["similar_raw"] or []

    cluster_out = None
    if c:
        cluster_out = ClusterOut(
            id=str(c.get("id", "")),
            label=c.get("label", ""),
            color=c.get("color", "#94a3b8"),
        )

    similar = []
    for item in similar_raw:
        sim_r = item.get("report")
        sim_tags = list(item.get("tags", []))
        if sim_r:
            similar.append(_neo4j_to_report_summary(dict(sim_r), sim_tags))

    return ReportDetail(
        id=r.get("id", ""),
        cve_id=r.get("cve_id", ""),
        title=r.get("title", ""),
        description=r.get("description", ""),
        published_at=str(r.get("published_at", "")),
        last_modified_at=str(r.get("last_modified_at", "")),
        cvss_score=float(r.get("cvss_score", 0)),
        cvss_version=r.get("cvss_version", ""),
        severity=r.get("severity", ""),
        affected_systems=list(r.get("affected_systems", [])),
        source_name=r.get("source_name", ""),
        source_url=r.get("source_url", ""),
        references=list(r.get("references", [])),
        summary=parse_summary(r.get("summary")),
        tags=tags,
        cluster=cluster_out,
        similar_reports=similar[:5],
    )
