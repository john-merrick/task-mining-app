from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session

from taskmining.db.models import Episode

logger = logging.getLogger(__name__)


@dataclass
class TaskSignals:
    cluster_label: str
    frequency_week: float
    avg_duration_min: float
    variance: float
    complexity: float
    episode_count: int


def compute_signals(session: Session, lookback_days: int = 30) -> list[TaskSignals]:
    import time

    cutoff = time.time() - (lookback_days * 86400)

    clusters = (
        session.query(
            Episode.cluster_label,
            func.count(Episode.id).label("count"),
            func.avg(Episode.duration_minutes).label("avg_dur"),
            func.avg(Episode.step_count).label("avg_steps"),
        )
        .filter(Episode.start_time >= cutoff)
        .filter(Episode.cluster_label.isnot(None))
        .group_by(Episode.cluster_label)
        .all()
    )

    weeks = max(lookback_days / 7, 1)
    results = []

    for cluster_label, count, avg_dur, avg_steps in clusters:
        durations = [
            ep.duration_minutes
            for ep in session.query(Episode)
            .filter(Episode.cluster_label == cluster_label, Episode.start_time >= cutoff)
            .all()
        ]
        variance = float(np.std(durations)) if len(durations) > 1 else 0.0

        results.append(TaskSignals(
            cluster_label=cluster_label,
            frequency_week=count / weeks,
            avg_duration_min=float(avg_dur or 0),
            variance=variance,
            complexity=float(avg_steps or 1),
            episode_count=count,
        ))

    logger.info("Computed signals for %d task clusters", len(results))
    return results
