import re
import time
import logging
from database.neo4j import get_session
from claude.prompts import SUMMARIZE_PROMPT
from config import settings

logger = logging.getLogger(__name__)

_client = None


def get_client():
    global _client
    if _client is None and settings.anthropic_api_key and settings.anthropic_api_key != "your_key_here":
        import anthropic
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


def _parse_summary(text: str) -> dict:
    sections = {
        "what_happened": "",
        "who_is_affected": "",
        "how_attack_works": "",
        "why_it_matters": "",
    }
    patterns = [
        ("what_happened", r"##\s*What Happened\s*\n(.*?)(?=##|\Z)"),
        ("who_is_affected", r"##\s*Who Is Affected\s*\n(.*?)(?=##|\Z)"),
        ("how_attack_works", r"##\s*How The Attack Works\s*\n(.*?)(?=##|\Z)"),
        ("why_it_matters", r"##\s*Why It Matters\s*\n(.*?)(?=##|\Z)"),
    ]
    for key, pattern in patterns:
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            sections[key] = match.group(1).strip()
    return sections


def summarize_new_reports() -> int:
    client = get_client()
    if client is None:
        logger.warning("Summarizer: no Anthropic API key configured, skipping summarization")
        return 0

    with get_session() as session:
        result = session.run(
            "MATCH (r:Report) WHERE r.summary IS NULL RETURN r.id AS id, r.cve_id AS cve_id, "
            "r.title AS title, r.description AS description, r.severity AS severity, "
            "r.cvss_score AS cvss_score, r.affected_systems AS affected_systems"
        )
        reports = [dict(rec) for rec in result]

    if not reports:
        logger.info("Summarizer: no reports need summarization")
        return 0

    total = 0
    batch_size = 10

    for i in range(0, len(reports), batch_size):
        batch = reports[i: i + batch_size]
        for report in batch:
            try:
                prompt = SUMMARIZE_PROMPT.format(
                    cve_id=report["cve_id"],
                    title=report["title"],
                    description=(report["description"] or "")[:1500],
                    severity=report["severity"],
                    cvss_score=report["cvss_score"],
                    affected_systems=", ".join(report["affected_systems"] or []) or "Unknown",
                )
                response = client.messages.create(
                    model="claude-haiku-4-5-20251001",
                    max_tokens=1000,
                    messages=[{"role": "user", "content": prompt}],
                )
                summary_text = response.content[0].text
                sections = _parse_summary(summary_text)
                summary_json = str(sections)

                with get_session() as session:
                    session.run(
                        "MATCH (r:Report {id: $id}) SET r.summary = $summary",
                        {"id": report["id"], "summary": summary_json},
                    )
                total += 1
            except Exception as e:
                logger.error(f"Summarizer: failed for {report['cve_id']}: {e}")

        if i + batch_size < len(reports):
            time.sleep(1)

    logger.info(f"Summarizer: generated summaries for {total} reports")
    return total
