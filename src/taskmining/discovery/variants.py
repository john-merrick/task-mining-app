from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def get_variants(event_log: pd.DataFrame) -> list[dict] | None:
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
        variants = pm4py.get_variants(log)

        result = []
        for variant_key, cases in sorted(variants.items(), key=lambda x: -len(x[1])):
            if isinstance(variant_key, tuple):
                activities = list(variant_key)
            else:
                activities = variant_key.split(",")

            result.append({
                "activities": activities,
                "frequency": len(cases),
                "case_ids": [str(c) for c in cases[:10]],
            })

        logger.info("Found %d variants", len(result))
        return result

    except Exception:
        logger.error("Variant analysis failed", exc_info=True)
        return None
