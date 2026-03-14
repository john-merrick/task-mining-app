from __future__ import annotations

from sqlalchemy.orm import Session

from taskmining.db.models import AutomationCandidate


def get_candidates(
    session: Session,
    min_roi: float | None = None,
    application_filter: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[AutomationCandidate]:
    query = session.query(AutomationCandidate).order_by(AutomationCandidate.rank)

    if min_roi is not None:
        query = query.filter(AutomationCandidate.roi_score >= min_roi)
    if application_filter:
        query = query.filter(
            AutomationCandidate.episode_cluster.contains(application_filter)
        )

    return query.offset(offset).limit(limit).all()


def get_candidate_count(session: Session) -> int:
    return session.query(AutomationCandidate).count()
