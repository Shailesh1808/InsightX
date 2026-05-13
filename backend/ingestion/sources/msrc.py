import logging
from datetime import datetime, timezone
import httpx
from ingestion.sources.nvd import ReportRecord, _cvss_to_severity

logger = logging.getLogger(__name__)

MSRC_UPDATES_URL = "https://api.msrc.microsoft.com/cvrf/v2.0/updates"

SEVERITY_TO_CVSS = {
    "Critical": 9.0,
    "Important": 7.5,
    "Moderate": 5.0,
    "Low": 2.0,
}


def fetch() -> list[ReportRecord]:
    try:
        with httpx.Client(timeout=30, headers={"Accept": "application/json"}) as client:
            resp = client.get(MSRC_UPDATES_URL)
            resp.raise_for_status()
            updates_data = resp.json()
    except Exception as e:
        logger.error(f"MSRC updates fetch error: {e}")
        return []

    values = updates_data.get("value", [])
    if not values:
        return []

    latest = sorted(values, key=lambda x: x.get("CurrentReleaseDate", ""), reverse=True)[0]
    doc_id = latest.get("ID", "")
    if not doc_id:
        return []

    try:
        with httpx.Client(timeout=60, headers={"Accept": "application/json"}) as client:
            resp = client.get(f"https://api.msrc.microsoft.com/cvrf/v2.0/cvrf/{doc_id}")
            resp.raise_for_status()
            doc = resp.json()
    except Exception as e:
        logger.error(f"MSRC document fetch error for {doc_id}: {e}")
        return []

    records = []
    vuln_list = doc.get("Vulnerability", [])

    for vuln in vuln_list:
        cve_id = vuln.get("CVE", "")
        if not cve_id or not cve_id.startswith("CVE-"):
            continue

        title_obj = vuln.get("Title", {})
        title = title_obj.get("Value", cve_id) if isinstance(title_obj, dict) else cve_id

        notes = vuln.get("Notes", [])
        description = ""
        for note in notes:
            if isinstance(note, dict) and note.get("Type") == 1:
                description = note.get("Value", "")
                break

        cvss_score = 0.0
        cvss_version = "unknown"
        for score_set in vuln.get("CVSSScoreSets", []):
            try:
                cvss_score = float(score_set.get("BaseScore", 0))
                cvss_version = "3.1"
                break
            except (ValueError, TypeError):
                continue

        if cvss_score == 0.0:
            threats = vuln.get("Threats", [])
            for threat in threats:
                if isinstance(threat, dict):
                    severity_val = threat.get("Description", {})
                    if isinstance(severity_val, dict):
                        sev_text = severity_val.get("Value", "")
                        cvss_score = SEVERITY_TO_CVSS.get(sev_text, 0.0)
                        if cvss_score > 0:
                            break

        if cvss_score == 0.0:
            continue

        products = []
        for pid in vuln.get("ProductStatuses", []):
            for p in pid.get("ProductID", []):
                for pt in doc.get("ProductTree", {}).get("FullProductName", []):
                    if isinstance(pt, dict) and pt.get("ProductID") == p:
                        products.append(pt.get("Value", ""))

        refs = []
        for ref in vuln.get("References", []):
            if isinstance(ref, dict):
                url = ref.get("URL", "")
                if url:
                    refs.append(url)

        pub_date = doc.get("DocumentTracking", {}).get("InitialReleaseDate", "")
        try:
            pub_dt = datetime.fromisoformat(pub_date.replace("Z", "+00:00"))
        except Exception:
            pub_dt = datetime.now(timezone.utc)

        records.append(ReportRecord(
            cve_id=cve_id,
            title=title,
            description=description or f"Microsoft security update for {cve_id}",
            published_at=pub_dt,
            last_modified_at=pub_dt,
            cvss_score=cvss_score,
            cvss_version=cvss_version,
            severity=_cvss_to_severity(cvss_score),
            affected_systems=list(set(products))[:10],
            source_name="MSRC",
            source_url=f"https://msrc.microsoft.com/update-guide/vulnerability/{cve_id}",
            references=refs[:10],
        ))

    logger.info(f"MSRC: fetched {len(records)} records from {doc_id}")
    return records
