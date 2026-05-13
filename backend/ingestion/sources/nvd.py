import time
import logging
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from typing import Optional
import httpx
from config import settings

logger = logging.getLogger(__name__)

NVD_API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
RESULTS_PER_PAGE = 2000


@dataclass
class ReportRecord:
    cve_id: str
    title: str
    description: str
    published_at: datetime
    last_modified_at: datetime
    cvss_score: float
    cvss_version: str
    severity: str
    affected_systems: list
    source_name: str
    source_url: str
    references: list
    extra_tags: list = field(default_factory=list)


def _cvss_to_severity(score: float) -> str:
    if score >= 9.0:
        return "CRITICAL"
    elif score >= 7.0:
        return "HIGH"
    elif score >= 4.0:
        return "MEDIUM"
    else:
        return "LOW"


def _extract_cvss(cve_item: dict) -> tuple[float, str]:
    metrics = cve_item.get("metrics", {})
    for key, version in [("cvssMetricV31", "3.1"), ("cvssMetricV30", "3.0"), ("cvssMetricV2", "2.0")]:
        entries = metrics.get(key, [])
        if entries:
            try:
                data = entries[0].get("cvssData", {})
                score = float(data.get("baseScore", 0.0))
                return score, version
            except (ValueError, KeyError):
                continue
    return 0.0, "unknown"


def _extract_affected(cve_item: dict) -> list[str]:
    affected = set()
    for config in cve_item.get("configurations", []):
        for node in config.get("nodes", []):
            for match in node.get("cpeMatch", []):
                criteria = match.get("criteria", "")
                parts = criteria.split(":")
                if len(parts) >= 5:
                    vendor = parts[3].replace("_", " ").title()
                    product = parts[4].replace("_", " ").title()
                    if vendor and product and vendor != "*":
                        affected.add(f"{vendor} {product}")
    return list(affected)[:10]


def fetch(is_first_run: bool = False) -> list[ReportRecord]:
    now = datetime.now(timezone.utc)
    days_back = 7 if is_first_run else 1
    start_date = now - timedelta(days=days_back)

    pub_start = start_date.strftime("%Y-%m-%dT%H:%M:%S.000")
    pub_end = now.strftime("%Y-%m-%dT%H:%M:%S.000")

    headers = {}
    if settings.nvd_api_key:
        headers["apiKey"] = settings.nvd_api_key

    records = []
    start_index = 0

    while True:
        # NVD requires literal colons in dates — don't use params dict (httpx encodes them)
        url = (
            f"{NVD_API_URL}?pubStartDate={pub_start}&pubEndDate={pub_end}"
            f"&resultsPerPage={RESULTS_PER_PAGE}&startIndex={start_index}"
        )
        try:
            with httpx.Client(timeout=30) as client:
                resp = client.get(url, headers=headers)
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.error(f"NVD fetch error at startIndex={start_index}: {e}")
            break

        vulnerabilities = data.get("vulnerabilities", [])
        total = data.get("totalResults", 0)

        for vuln in vulnerabilities:
            cve = vuln.get("cve", {})
            cve_id = cve.get("id", "")
            if not cve_id:
                continue

            descriptions = cve.get("descriptions", [])
            desc = next((d["value"] for d in descriptions if d.get("lang") == "en"), "")

            published = cve.get("published", "")
            modified = cve.get("lastModified", "")
            try:
                pub_dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
                mod_dt = datetime.fromisoformat(modified.replace("Z", "+00:00"))
            except Exception:
                continue

            cvss_score, cvss_version = _extract_cvss(cve)
            if cvss_score == 0.0:
                continue

            refs = [r.get("url", "") for r in cve.get("references", []) if r.get("url")]
            affected = _extract_affected(cve)

            records.append(ReportRecord(
                cve_id=cve_id,
                title=f"{cve_id}: {desc[:80]}".strip(": "),
                description=desc,
                published_at=pub_dt,
                last_modified_at=mod_dt,
                cvss_score=cvss_score,
                cvss_version=cvss_version,
                severity=_cvss_to_severity(cvss_score),
                affected_systems=affected,
                source_name="NVD",
                source_url=f"https://nvd.nist.gov/vuln/detail/{cve_id}",
                references=refs[:10],
            ))

        start_index += len(vulnerabilities)
        if start_index >= total:
            break

        time.sleep(0.6)

    logger.info(f"NVD: fetched {len(records)} records")
    return records
