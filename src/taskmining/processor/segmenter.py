from __future__ import annotations

import logging
from collections import Counter

from sqlalchemy.orm import Session

from taskmining.config import settings
from taskmining.db.models import RawEvent

logger = logging.getLogger(__name__)

MIN_EVENTS_PER_EPISODE = 3


def segment_events(
    session: Session,
    start_ts: float,
    end_ts: float,
    gap_threshold_sec: float | None = None,
) -> list[list[RawEvent]]:
    threshold = gap_threshold_sec or settings.gap_threshold_sec

    events = (
        session.query(RawEvent)
        .filter(RawEvent.timestamp >= start_ts, RawEvent.timestamp <= end_ts)
        .filter(RawEvent.event_type != "screenshot")
        .order_by(RawEvent.timestamp)
        .all()
    )

    if not events:
        return []

    segments: list[list[RawEvent]] = []
    current_segment: list[RawEvent] = [events[0]]

    for prev, curr in zip(events[:-1], events[1:]):
        time_gap = curr.timestamp - prev.timestamp
        app_changed = (
            curr.application != prev.application
            and curr.application is not None
            and prev.application is not None
        )

        if time_gap > threshold or app_changed:
            segments.append(current_segment)
            current_segment = [curr]
        else:
            current_segment.append(curr)

    if current_segment:
        segments.append(current_segment)

    merged = _merge_short_segments(segments)

    logger.info(
        "Segmented %d events into %d episodes (from %d raw segments)",
        len(events),
        len(merged),
        len(segments),
    )
    return merged


def _merge_short_segments(segments: list[list[RawEvent]]) -> list[list[RawEvent]]:
    if not segments:
        return []

    result: list[list[RawEvent]] = []
    for seg in segments:
        if len(seg) < MIN_EVENTS_PER_EPISODE and result:
            result[-1].extend(seg)
        else:
            result.append(seg)

    return result


def get_primary_application(events: list[RawEvent]) -> str | None:
    apps = [e.application for e in events if e.application]
    if not apps:
        return None
    counter = Counter(apps)
    return counter.most_common(1)[0][0]
