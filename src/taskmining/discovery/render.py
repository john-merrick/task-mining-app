from __future__ import annotations

import logging
import shutil
import tempfile
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def _check_graphviz() -> bool:
    if not shutil.which("dot"):
        logger.error(
            "Graphviz is not installed. Process map SVG rendering requires Graphviz. "
            "Install with: brew install graphviz"
        )
        return False
    return True


def render_petri_net_svg(net, im, fm) -> str | None:
    if not _check_graphviz():
        return None
    try:
        import pm4py

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "process.svg"
            pm4py.save_vis_petri_net(net, im, fm, str(filepath))
            return filepath.read_text()
    except Exception:
        logger.error("Petri net SVG rendering failed", exc_info=True)
        return None


def render_dfg_svg(event_log: pd.DataFrame) -> str | None:
    if event_log.empty:
        return None

    if not _check_graphviz():
        return None

    try:
        import pm4py

        log = pm4py.format_dataframe(
            event_log,
            case_id="case:concept:name",
            activity_key="concept:name",
            timestamp_key="time:timestamp",
        )
        dfg, start, end = pm4py.discover_dfg(log)

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "dfg.svg"
            pm4py.save_vis_dfg(dfg, start, end, str(filepath))
            return filepath.read_text()
    except Exception:
        logger.error("DFG SVG rendering failed", exc_info=True)
        return None
