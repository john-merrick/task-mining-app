from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from taskmining.api.deps import get_db
from taskmining.api.schemas import EventOut
from taskmining.db.models import RawEvent

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventOut])
def list_events(
    start_ts: float | None = None,
    end_ts: float | None = None,
    event_type: str | None = None,
    application: str | None = None,
    limit: int = Query(default=100, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(RawEvent)
    if start_ts:
        query = query.filter(RawEvent.timestamp >= start_ts)
    if end_ts:
        query = query.filter(RawEvent.timestamp <= end_ts)
    if event_type:
        query = query.filter(RawEvent.event_type == event_type)
    if application:
        query = query.filter(RawEvent.application == application)

    return query.order_by(RawEvent.timestamp.desc()).offset(offset).limit(limit).all()
