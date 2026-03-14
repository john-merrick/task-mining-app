from __future__ import annotations

import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import func

from taskmining.api.deps import get_db
from taskmining.api.routers import candidates, episodes, events, processes, processing, recorder
from taskmining.api.schemas import CandidateOut, StatsOut
from taskmining.db.engine import get_engine, init_db
from taskmining.db.models import AutomationCandidate, Episode, RawEvent


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Task Mining",
    description="Local, privacy-first task mining application",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(events.router)
app.include_router(episodes.router)
app.include_router(processes.router)
app.include_router(candidates.router)
app.include_router(recorder.router)
app.include_router(processing.router)


@app.get("/api/stats", response_model=StatsOut)
def get_stats():
    db = next(get_db())
    try:
        today_start = time.time() - (time.time() % 86400)

        total_events = db.query(func.count(RawEvent.id)).scalar() or 0
        total_episodes = db.query(func.count(Episode.id)).scalar() or 0
        total_candidates = db.query(func.count(AutomationCandidate.id)).scalar() or 0
        events_today = (
            db.query(func.count(RawEvent.id))
            .filter(RawEvent.timestamp >= today_start)
            .scalar() or 0
        )
        episodes_today = (
            db.query(func.count(Episode.id))
            .filter(Episode.start_time >= today_start)
            .scalar() or 0
        )

        top = db.query(AutomationCandidate).order_by(AutomationCandidate.rank).first()
        top_candidate = CandidateOut.model_validate(top) if top else None

        from taskmining.api.routers.recorder import _get_recorder_status
        recorder_status = _get_recorder_status()

        return StatsOut(
            total_events=total_events,
            total_episodes=total_episodes,
            total_candidates=total_candidates,
            recorder_running=recorder_status.running,
            events_today=events_today,
            episodes_today=episodes_today,
            top_candidate=top_candidate,
        )
    finally:
        db.close()


# Serve frontend static files in production
static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = static_dir / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(static_dir / "index.html")
