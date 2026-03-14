from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from taskmining.api.deps import get_db
from taskmining.api.schemas import EpisodeDetailOut, EpisodeOut, EventOut
from taskmining.db.models import Episode, EpisodeEvent, RawEvent

router = APIRouter(prefix="/api/episodes", tags=["episodes"])


@router.get("", response_model=list[EpisodeOut])
def list_episodes(
    start_ts: float | None = None,
    end_ts: float | None = None,
    application: str | None = None,
    cluster_label: str | None = None,
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Episode)
    if start_ts:
        query = query.filter(Episode.start_time >= start_ts)
    if end_ts:
        query = query.filter(Episode.end_time <= end_ts)
    if application:
        query = query.filter(Episode.primary_application == application)
    if cluster_label:
        query = query.filter(Episode.cluster_label == cluster_label)

    return query.order_by(Episode.start_time.desc()).offset(offset).limit(limit).all()


@router.get("/{episode_id}", response_model=EpisodeDetailOut)
def get_episode(episode_id: int, db: Session = Depends(get_db)):
    episode = db.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    links = db.query(EpisodeEvent).filter(EpisodeEvent.episode_id == episode_id).all()
    event_ids = [link.event_id for link in links]
    events = (
        db.query(RawEvent)
        .filter(RawEvent.id.in_(event_ids))
        .order_by(RawEvent.timestamp)
        .all()
    )

    return EpisodeDetailOut(
        id=episode.id,
        start_time=episode.start_time,
        end_time=episode.end_time,
        duration_minutes=episode.duration_minutes,
        primary_application=episode.primary_application,
        task_description=episode.task_description,
        step_count=episode.step_count,
        cluster_label=episode.cluster_label,
        events=[EventOut.model_validate(e) for e in events],
    )
