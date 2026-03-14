from __future__ import annotations

import logging
import time

from sqlalchemy.orm import Session

from taskmining.db.models import Episode, EpisodeEvent
from taskmining.processor.clustering import cluster_episodes
from taskmining.processor.embeddings import (
    compute_embedding,
    compute_embeddings_batch,
    embedding_to_bytes,
)
from taskmining.processor.labeller import label_episode
from taskmining.processor.segmenter import get_primary_application, segment_events

logger = logging.getLogger(__name__)


def run_processing(
    session: Session,
    start_ts: float,
    end_ts: float,
    skip_embeddings: bool = False,
    skip_labelling: bool = False,
) -> int:
    # Delete existing episodes in the date range (idempotent)
    existing = (
        session.query(Episode)
        .filter(Episode.start_time >= start_ts, Episode.end_time <= end_ts)
        .all()
    )
    for ep in existing:
        session.delete(ep)
    session.flush()

    # Segment raw events into episodes
    segments = segment_events(session, start_ts, end_ts)
    if not segments:
        logger.info("No events to process in range")
        return 0

    logger.info("Processing %d segments into episodes", len(segments))

    episodes: list[Episode] = []
    for segment in segments:
        start = segment[0].timestamp
        end = segment[-1].timestamp
        duration = (end - start) / 60.0
        primary_app = get_primary_application(segment)

        applications = [e.application for e in segment if e.application]
        window_titles = [e.window_title for e in segment if e.window_title]

        # LLM labelling
        description = None
        if not skip_labelling:
            description = label_episode(
                applications, window_titles, duration, len(segment)
            )
        if not description:
            description = f"{primary_app or 'Unknown'} activity"

        episode = Episode(
            start_time=start,
            end_time=end,
            duration_minutes=round(duration, 2),
            primary_application=primary_app,
            task_description=description,
            step_count=len(segment),
        )
        session.add(episode)
        session.flush()  # Get the episode ID

        # Link events to episode
        for event in segment:
            link = EpisodeEvent(episode_id=episode.id, event_id=event.id)
            session.add(link)

        episodes.append(episode)

    # Compute embeddings
    if not skip_embeddings and episodes:
        logger.info("Computing embeddings for %d episodes", len(episodes))
        try:
            text_groups = []
            for ep in episodes:
                titles = (
                    session.query(EpisodeEvent)
                    .filter(EpisodeEvent.episode_id == ep.id)
                    .all()
                )
                window_titles = []
                for link in titles:
                    from taskmining.db.models import RawEvent
                    evt = session.get(RawEvent, link.event_id)
                    if evt and evt.window_title:
                        window_titles.append(evt.window_title)
                text_groups.append(list(dict.fromkeys(window_titles)) or [ep.task_description or ""])

            embeddings = compute_embeddings_batch(text_groups)
            for ep, emb in zip(episodes, embeddings):
                ep.embedding = embedding_to_bytes(emb)
        except Exception:
            logger.warning("Embedding computation failed, continuing without", exc_info=True)

    # Clustering
    episodes_with_embeddings = [
        (ep.id, ep.embedding) for ep in episodes if ep.embedding is not None
    ]
    if episodes_with_embeddings:
        logger.info("Clustering %d episodes", len(episodes_with_embeddings))
        cluster_map = cluster_episodes(episodes_with_embeddings)
        for ep in episodes:
            if ep.id in cluster_map:
                ep.cluster_label = cluster_map[ep.id]
            elif ep.primary_application:
                ep.cluster_label = f"app:{ep.primary_application}"

    session.commit()
    logger.info("Processing complete: %d episodes created", len(episodes))
    return len(episodes)


def process_date_range(session: Session, days_back: int = 1) -> int:
    now = time.time()
    start_ts = now - (days_back * 86400)
    return run_processing(session, start_ts, now)
