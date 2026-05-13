import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

from database.postgres import get_engine
from database.init_db import init_postgres
from database.neo4j import init_neo4j
from ingestion.scheduler import start_scheduler, catchup_check
from api.routes import auth, reports, search, tags, graph, pipeline as pipeline_route

app = FastAPI(title="InsightX API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://frontend:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(reports.router)
app.include_router(search.router)
app.include_router(tags.router)
app.include_router(graph.router)
app.include_router(pipeline_route.router)


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    print("[InsightX] Starting up...")

    get_engine()
    init_postgres()

    init_neo4j()

    start_scheduler()
    catchup_check()

    print("[InsightX] Server running on http://0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
