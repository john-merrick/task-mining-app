from __future__ import annotations

import logging
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy.orm import Session

from taskmining.db.models import Episode, EpisodeEvent, RawEvent

logger = logging.getLogger(__name__)


def episodes_to_event_log(
    session: Session,
    episode_ids: list[int] | None = None,
    cluster_label: str | None = None,
    abstraction: str = "application",  # "application" or "detailed"
) -> pd.DataFrame:
    query = session.query(Episode)
    if episode_ids:
        query = query.filter(Episode.id.in_(episode_ids))
    if cluster_label:
        query = query.filter(Episode.cluster_label == cluster_label)

    episodes = query.order_by(Episode.start_time).all()
    if not episodes:
        return pd.DataFrame()

    rows = []
    for episode in episodes:
        case_id = str(episode.id)
        links = (
            session.query(EpisodeEvent)
            .filter(EpisodeEvent.episode_id == episode.id)
            .all()
        )
        event_ids = [link.event_id for link in links]
        events = (
            session.query(RawEvent)
            .filter(RawEvent.id.in_(event_ids))
            .order_by(RawEvent.timestamp)
            .all()
        )

        for evt in events:
            if abstraction == "detailed":
                activity = f"{evt.application or 'Unknown'}: {evt.element_description or evt.window_title or evt.event_type}"
            else:
                activity = evt.application or "Unknown"

            rows.append({
                "case:concept:name": case_id,
                "concept:name": activity,
                "time:timestamp": datetime.fromtimestamp(evt.timestamp, tz=timezone.utc),
                "event_type": evt.event_type,
            })

    df = pd.DataFrame(rows)
    logger.info("Built event log: %d events across %d cases", len(df), len(episodes))
    return df
