import logging
from datetime import datetime, timezone, timedelta
import httpx
from ingestion.sources.nvd import ReportRecord, _cvss_to_severity

logger = logging.getLogger(__name__)

REDHAT_API_URL = "https://access.redhat.com/hydra/rest/securitydata/cve.json"


def fetch(is_first_run: bool = False) -> list[ReportRecord]:
    days_back = 7 if is_first_run else 1
    after = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%d")

    records = []
    page = 1

    while True:
        try:
            with httpx.Client(timeout=30) as client:
                resp = client.get(
                    REDHAT_API_URL,
                    params={"after": after, "per_page": 100, "page": page},
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception as e:
            logger.error(f"RedHat fetch error (page {page}): {e}")
            break

        if not data:
            break

        for item in data:
            if not item or not isinstance(item, dict):
                continue
            cve_id = item.get("CVE", "")
            if not cve_id:
                continue

            cvss_score = 0.0
            cvss_version = "unknown"
            if item.get("cvss3_score"):
                try:
                    cvss_score = float(item["cvss3_score"])
                    cvss_version = "3.1"
                except (ValueError, TypeError):
                    pass
            elif item.get("cvss_score"):
                try:
                    cvss_score = float(item["cvss_score"])
                    cvss_version = "2.0"
                except (ValueError, TypeError):
                    pass

            if cvss_score == 0.0:
                continue

            pub_date = item.get("public_date", "")
            try:
                pub_dt = datetime.fromisoformat(pub_date.replace("Z", "+00:00"))
            except Exception:
                pub_dt = datetime.now(timezone.utc)

            bugzilla = item.get("bugzilla_description", "") or item.get("bugzilla", {}).get("description", "")
            description = bugzilla or f"Red Hat security advisory for {cve_id}"

            affected = []
            for pkg in item.get("affected_packages", []):
                if isinstance(pkg, str):
                    affected.append(pkg.split(":")[0])
            affected = list(set(affected))[:10]

            refs = []
            if item.get("resource_url"):
                refs.append(item["resource_url"])
            for bug in item.get("bugzilla", {}).get("url", []) if isinstance(item.get("bugzilla"), dict) else []:
                refs.append(bug)

            records.append(ReportRecord(
                cve_id=cve_id,
                title=f"{cve_id}: {description[:80]}",
                description=description,
                published_at=pub_dt,
                last_modified_at=pub_dt,
                cvss_score=cvss_score,
                cvss_version=cvss_version,
                severity=_cvss_to_severity(cvss_score),
                affected_systems=affected,
                source_name="Red Hat",
                source_url=f"https://access.redhat.com/security/cve/{cve_id}",
                references=refs[:10],
            ))

        if len(data) < 100:
            break
        page += 1

    logger.info(f"Red Hat: fetched {len(records)} records")
    return records
