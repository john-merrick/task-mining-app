from __future__ import annotations

import logging
import pickle

import pandas as pd

logger = logging.getLogger(__name__)


def discover_process(
    event_log: pd.DataFrame,
    miner_type: str = "inductive",
) -> tuple[object, object, object] | None:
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

        if miner_type == "alpha":
            net, im, fm = pm4py.discover_petri_net_alpha(log)
        elif miner_type == "heuristics":
            net, im, fm = pm4py.discover_petri_net_heuristics(log)
        else:
            net, im, fm = pm4py.discover_petri_net_inductive(log)

        logger.info("Discovered %s process model: %d places, %d transitions",
                     miner_type, len(net.places), len(net.transitions))
        return net, im, fm

    except Exception:
        logger.error("Process discovery failed", exc_info=True)
        return None


def serialize_petri_net(net, im, fm) -> bytes:
    return pickle.dumps((net, im, fm))


def deserialize_petri_net(data: bytes) -> tuple:
    return pickle.loads(data)
