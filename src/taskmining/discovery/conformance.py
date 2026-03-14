from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def check_conformance(
    event_log: pd.DataFrame,
    net,
    im,
    fm,
) -> dict | None:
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

        fitness = pm4py.fitness_token_based_replay(log, net, im, fm)

        logger.info("Conformance fitness: %.2f", fitness.get("average_trace_fitness", 0))
        return {
            "average_trace_fitness": fitness.get("average_trace_fitness", 0),
            "log_fitness": fitness.get("log_fitness", 0),
            "percentage_of_fitting_traces": fitness.get("percentage_of_fitting_traces", 0),
        }
    except Exception:
        logger.error("Conformance checking failed", exc_info=True)
        return None
