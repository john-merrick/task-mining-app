from __future__ import annotations

import logging
import time

from sqlalchemy.orm import Session

from taskmining.db.models import AutomationCandidate
from taskmining.ranking.signals import TaskSignals, compute_signals

logger = logging.getLogger(__name__)


def compute_roi(signal: TaskSignals) -> float:
    complexity = max(signal.complexity, 1.0)
    return (signal.frequency_week * signal.avg_duration_min) / complexity


def rank_automation_candidates(
    session: Session,
    lookback_days: int = 30,
) -> list[AutomationCandidate]:
    signals = compute_signals(session, lookback_days)
    if not signals:
        return []

    scored = [(s, compute_roi(s)) for s in signals]
    scored.sort(key=lambda x: -x[1])

    # Clear existing candidates
    session.query(AutomationCandidate).delete()
    session.flush()

    now = time.time()
    candidates = []
    for rank, (signal, roi) in enumerate(scored, 1):
        candidate = AutomationCandidate(
            episode_cluster=signal.cluster_label,
            frequency_week=signal.frequency_week,
            avg_duration_min=signal.avg_duration_min,
            variance=signal.variance,
            complexity=signal.complexity,
            roi_score=round(roi, 2),
            rank=rank,
            updated_at=now,
        )
        session.add(candidate)
        candidates.append(candidate)

    session.commit()
    logger.info("Ranked %d automation candidates", len(candidates))
    return candidates
