import re
import logging
from bs4 import BeautifulSoup
from ingestion.sources.nvd import ReportRecord

logger = logging.getLogger(__name__)

CVE_PATTERN = re.compile(r"^CVE-\d{4}-\d{4,}$")
MAX_DESC_LENGTH = 2000


def _strip_html(text: str) -> str:
    if not text:
        return ""
    soup = BeautifulSoup(text, "lxml")
    return soup.get_text(separator=" ")


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse(records: list[ReportRecord]) -> list[ReportRecord]:
    cleaned = []
    skipped = 0

    for record in records:
        if not CVE_PATTERN.match(record.cve_id):
            skipped += 1
            continue

        if record.cvss_score == 0.0:
            skipped += 1
            continue

        record.description = _normalize_whitespace(_strip_html(record.description))
        record.description = record.description[:MAX_DESC_LENGTH]

        record.title = _normalize_whitespace(_strip_html(record.title))
        if not record.title:
            record.title = record.cve_id

        record.affected_systems = [
            _normalize_whitespace(s) for s in record.affected_systems if s
        ]
        record.references = [r for r in record.references if r and r.startswith("http")]

        cleaned.append(record)

    if skipped:
        logger.info(f"Parser: skipped {skipped} invalid records")

    return cleaned
