import logging
from datetime import datetime, timezone
import httpx
from ingestion.sources.nvd import ReportRecord, _cvss_to_severity

logger = logging.getLogger(__name__)

CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def fetch(nvd_records: list[ReportRecord] = None) -> list[ReportRecord]:
    nvd_map = {r.cve_id: r for r in (nvd_records or [])}

    try:
        with httpx.Client(timeout=30) as client:
            resp = client.get(CISA_KEV_URL)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        logger.error(f"CISA KEV fetch error: {e}")
        return []

    records = []
    vulnerabilities = data.get("vulnerabilities", [])

    for vuln in vulnerabilities:
        cve_id = vuln.get("cveID", "")
        if not cve_id:
            continue

        if cve_id in nvd_map:
            existing = nvd_map[cve_id]
            existing.extra_tags.append("Actively Exploited")
            continue

        date_added = vuln.get("dateAdded", "")
        try:
            pub_dt = datetime.strptime(date_added, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except Exception:
            pub_dt = datetime.now(timezone.utc)

        product = vuln.get("product", "")
        vendor = vuln.get("vendorProject", "")
        description = vuln.get("shortDescription", "") or vuln.get("vulnerabilityName", "")
        vuln_name = vuln.get("vulnerabilityName", cve_id)

        cvss_score = 7.0
        cvss_version = "unknown"

        records.append(ReportRecord(
            cve_id=cve_id,
            title=vuln_name,
            description=description,
            published_at=pub_dt,
            last_modified_at=pub_dt,
            cvss_score=cvss_score,
            cvss_version=cvss_version,
            severity=_cvss_to_severity(cvss_score),
            affected_systems=[f"{vendor} {product}".strip()] if vendor or product else [],
            source_name="CISA KEV",
            source_url=f"https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
            references=[],
            extra_tags=["Actively Exploited"],
        ))

    logger.info(f"CISA KEV: fetched {len(records)} new records (plus tagged existing NVD entries)")
    return records
