import logging
import pytz
from datetime import datetime, timezone
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from database.neo4j import get_session

logger = logging.getLogger(__name__)

EST = pytz.timezone("America/New_York")
_scheduler = None


def _get_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is None:
        jobstores = {"default": MemoryJobStore()}
        _scheduler = BackgroundScheduler(jobstores=jobstores, timezone=EST)
    return _scheduler


def _run_scheduled():
    from ingestion.pipeline import run_pipeline
    now_est = datetime.now(EST)
    today = now_est.date()
    hour = now_est.hour
    scheduled_for = EST.localize(
        datetime(today.year, today.month, today.day, 9 if hour < 14 else 18)
    ).astimezone(timezone.utc)
    run_pipeline(run_type="scheduled", scheduled_for=scheduled_for)


def _had_successful_run(scheduled_dt: datetime) -> bool:
    scheduled_utc = scheduled_dt.astimezone(timezone.utc).isoformat()
    with get_session() as session:
        result = session.run(
            """
            MATCH (p:PipelineRun)
            WHERE p.scheduled_for = $scheduled_for AND p.status = 'success'
            RETURN count(p) AS cnt
            """,
            {"scheduled_for": scheduled_utc},
        ).single()
    return result["cnt"] > 0 if result else False


def catchup_check():
    now_est = datetime.now(EST)
    today = now_est.date()

    scheduled_times = [
        EST.localize(datetime(today.year, today.month, today.day, 9, 0, 0)),
        EST.localize(datetime(today.year, today.month, today.day, 18, 0, 0)),
    ]

    from ingestion.pipeline import run_pipeline

    for scheduled_dt in scheduled_times:
        if now_est > scheduled_dt:
            had_run = False
            try:
                had_run = _had_successful_run(scheduled_dt)
            except Exception as e:
                logger.warning(f"[Catchup] Could not check pipeline history: {e}")

            time_label = scheduled_dt.strftime("%H:%M")
            if had_run:
                logger.info(f"[Catchup] {time_label} job: found successful run, skipping")
                print(f"[Catchup] {time_label} job: found successful run, skipping")
            else:
                logger.info(f"[Catchup] {time_label} job: no run found, executing now")
                print(f"[Catchup] {time_label} job: no run found, executing now")
                run_pipeline(
                    run_type="catchup",
                    scheduled_for=scheduled_dt.astimezone(timezone.utc),
                )

    print("[InsightX] Catchup check complete")


def start_scheduler():
    scheduler = _get_scheduler()
    scheduler.add_job(
        _run_scheduled,
        "cron",
        hour=9,
        minute=0,
        id="morning_run",
        replace_existing=True,
    )
    scheduler.add_job(
        _run_scheduled,
        "cron",
        hour=18,
        minute=0,
        id="evening_run",
        replace_existing=True,
    )
    scheduler.start()
    print("[InsightX] Scheduler started — jobs at 09:00 and 18:00 EST")
    return scheduler
