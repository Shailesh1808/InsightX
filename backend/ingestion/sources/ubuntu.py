import logging
from datetime import datetime, timezone
import httpx
from ingestion.sources.nvd import ReportRecord, _cvss_to_severity

logger = logging.getLogger(__name__)

UBUNTU_CVES_URL = "https://ubuntu.com/security/cves.json"


def fetch() -> list[ReportRecord]:
    try:
        with httpx.Client(timeout=30) as client:
            resp = client.get(
                UBUNTU_CVES_URL,
                params={"limit": 100},
            )
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        logger.error(f"Ubuntu fetch error: {e}")
        return []

    records = []
    cves = data if isinstance(data, list) else data.get("cves", [])

    for item in cves:
        cve_id = item.get("id", "")
        if not cve_id or not cve_id.startswith("CVE-"):
            continue

        cvss_score = 0.0
        cvss_version = "unknown"
        if item.get("cvss3"):
            try:
                cvss_score = float(item["cvss3"])
                cvss_version = "3.1"
            except (ValueError, TypeError):
                pass
        elif item.get("cvss2"):
            try:
                cvss_score = float(item["cvss2"])
                cvss_version = "2.0"
            except (ValueError, TypeError):
                pass

        if cvss_score == 0.0:
            continue

        description = item.get("description", "") or f"Ubuntu security advisory for {cve_id}"

        pub_date = item.get("published", "") or item.get("date_made_public", "")
        try:
            pub_dt = datetime.fromisoformat(pub_date.replace("Z", "+00:00"))
        except Exception:
            pub_dt = datetime.now(timezone.utc)

        packages = []
        for pkg in item.get("packages", []):
            if isinstance(pkg, dict):
                name = pkg.get("name", "")
                if name:
                    packages.append(f"Ubuntu {name}")
            elif isinstance(pkg, str):
                packages.append(f"Ubuntu {pkg}")

        refs = []
        for ref in item.get("references", []):
            if isinstance(ref, str):
                refs.append(ref)
            elif isinstance(ref, dict):
                url = ref.get("url", "")
                if url:
                    refs.append(url)

        records.append(ReportRecord(
            cve_id=cve_id,
            title=f"{cve_id}: {description[:80]}",
            description=description,
            published_at=pub_dt,
            last_modified_at=pub_dt,
            cvss_score=cvss_score,
            cvss_version=cvss_version,
            severity=_cvss_to_severity(cvss_score),
            affected_systems=packages[:10],
            source_name="Ubuntu",
            source_url=f"https://ubuntu.com/security/{cve_id}",
            references=refs[:10],
        ))

    logger.info(f"Ubuntu: fetched {len(records)} records")
    return records
