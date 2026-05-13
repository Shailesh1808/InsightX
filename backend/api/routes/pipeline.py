import uuid
import threading
import pytz
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from database.neo4j import get_session
from api.middleware import get_current_user
from api.schemas import PipelineStatusResponse, PipelineRunOut, PipelineTriggerResponse

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])
EST = pytz.timezone("America/New_York")


@router.get("/status", response_model=PipelineStatusResponse)
def pipeline_status(_user: dict = Depends(get_current_user)):
    with get_session() as session:
        result = session.run(
            """
            MATCH (p:PipelineRun)
            RETURN p
            ORDER BY p.started_at DESC
            LIMIT 1
            """
        ).single()

    last_run = None
    if result:
        p = dict(result["p"])
        last_run = PipelineRunOut(
            finished_at=str(p.get("finished_at", "")) or None,
            status=p.get("status", "unknown"),
            reports_fetched=int(p.get("reports_fetched", 0)),
            new_reports=int(p.get("new_reports", 0)),
        )

    now_est = datetime.now(EST)
    today = now_est.date()
    next_runs = []
    for hour in [9, 18]:
        candidate = EST.localize(datetime(today.year, today.month, today.day, hour, 0, 0))
        if candidate <= now_est:
            from datetime import timedelta
            candidate = candidate.replace(day=today.day + 1) if today.day + 1 <= 28 else candidate
        next_runs.append(candidate.astimezone(timezone.utc).isoformat())

    return PipelineStatusResponse(last_run=last_run, next_runs=next_runs)


@router.post("/run", response_model=PipelineTriggerResponse)
def trigger_pipeline(_user: dict = Depends(get_current_user)):
    run_id = str(uuid.uuid4())

    def _run():
        from ingestion.pipeline import run_pipeline
        run_pipeline(run_type="manual", scheduled_for=datetime.now(timezone.utc))

    t = threading.Thread(target=_run, daemon=True)
    t.start()

    return PipelineTriggerResponse(message="Pipeline started", run_id=run_id)
