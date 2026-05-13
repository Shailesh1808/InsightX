from fastapi import APIRouter, Depends
from api.middleware import get_current_user
from api.schemas import SearchRequest, SearchResponse, ReportSummary
from claude.rag import search as rag_search
from database.neo4j import get_session

router = APIRouter(prefix="/api/search", tags=["search"])


def _fetch_report_summary(cve_id: str) -> ReportSummary | None:
    with get_session() as session:
        result = session.run(
            """
            MATCH (r:Report {cve_id: $cve_id})
            OPTIONAL MATCH (r)-[:HAS_TAG]->(t:Tag)
            RETURN r, collect(t.name) AS tags
            """,
            {"cve_id": cve_id},
        ).single()
    if not result:
        return None
    r = dict(result["r"])
    return ReportSummary(
        id=r.get("id", ""),
        cve_id=r.get("cve_id", ""),
        title=r.get("title", ""),
        published_at=str(r.get("published_at", "")),
        cvss_score=float(r.get("cvss_score", 0)),
        severity=r.get("severity", ""),
        affected_systems=list(r.get("affected_systems", [])),
        source_name=r.get("source_name", ""),
        tags=list(result["tags"]),
        has_summary=bool(r.get("summary")),
    )


@router.post("", response_model=SearchResponse)
def search(body: SearchRequest, _user: dict = Depends(get_current_user)):
    result = rag_search(body.query)

    source_summaries = []
    for cve_id in result.get("sources", []):
        summary = _fetch_report_summary(cve_id)
        if summary:
            source_summaries.append(summary)

    return SearchResponse(
        answer=result.get("answer", ""),
        sources=source_summaries,
    )
