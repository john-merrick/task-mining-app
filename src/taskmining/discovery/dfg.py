from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def discover_dfg(event_log: pd.DataFrame) -> dict[tuple[str, str], int] | None:
    if event_log.empty:
        return None

    try:
        import pm4py

        log = pm4py.format_dataframe(
            event_log,
            case_id="case:concept:name",
            activity_key="concept:name",
            timestamp_key="time:timestamp",
        )
        dfg, start_activities, end_activities = pm4py.discover_dfg(log)

        logger.info("DFG: %d edges, %d start activities, %d end activities",
                     len(dfg), len(start_activities), len(end_activities))
        return {
            "dfg": dict(dfg),
            "start_activities": dict(start_activities),
            "end_activities": dict(end_activities),
        }
    except Exception:
        logger.error("DFG discovery failed", exc_info=True)
        return None
