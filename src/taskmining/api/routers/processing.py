from __future__ import annotations

import threading
import time
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from taskmining.api.deps import get_db
from taskmining.api.schemas import ProcessingRequestIn
from taskmining.db.engine import get_session_factory, get_engine
from taskmining.processor.batch import run_processing

router = APIRouter(prefix="/api/processing", tags=["processing"])

_jobs: dict[str, dict] = {}


@router.post("/run")
def trigger_processing(req: ProcessingRequestIn, db: Session = Depends(get_db)):
    job_id = str(uuid.uuid4())[:8]
    now = time.time()
    start_ts = now - (req.days_back * 86400)

    _jobs[job_id] = {"status": "running", "started_at": now, "result": None}

    def _run():
        session_factory = get_session_factory(get_engine())
        session = session_factory()
        try:
            count = run_processing(
                session, start_ts, now,
                skip_embeddings=req.skip_embeddings,
                skip_labelling=req.skip_labelling,
            )
            _jobs[job_id] = {"status": "complete", "started_at": now, "result": {"episodes": count}}
        except Exception as e:
            _jobs[job_id] = {"status": "failed", "started_at": now, "result": {"error": str(e)}}
        finally:
            session.close()

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    return {"job_id": job_id, "status": "running"}


@router.get("/{job_id}/status")
def processing_status(job_id: str):
    job = _jobs.get(job_id)
    if not job:
        return {"job_id": job_id, "status": "not_found"}
    return {"job_id": job_id, **job}
