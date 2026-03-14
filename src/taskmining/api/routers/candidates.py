from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from taskmining.api.deps import get_db
from taskmining.api.schemas import CandidateOut
from taskmining.ranking.backlog import get_candidates
from taskmining.ranking.roi import rank_automation_candidates

router = APIRouter(prefix="/api/candidates", tags=["candidates"])


@router.get("", response_model=list[CandidateOut])
def list_candidates(
    min_roi: float | None = None,
    application: str | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return get_candidates(db, min_roi=min_roi, application_filter=application, limit=limit, offset=offset)


@router.post("/refresh", response_model=list[CandidateOut])
def refresh_candidates(
    lookback_days: int = Query(default=30, le=365),
    db: Session = Depends(get_db),
):
    return rank_automation_candidates(db, lookback_days)
