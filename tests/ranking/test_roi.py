from taskmining.ranking.roi import compute_roi
from taskmining.ranking.signals import TaskSignals


def test_roi_formula():
    signal = TaskSignals(
        cluster_label="test",
        frequency_week=10,
        avg_duration_min=5,
        variance=1.0,
        complexity=2,
        episode_count=30,
    )
    assert compute_roi(signal) == 25.0


def test_roi_zero_complexity():
    signal = TaskSignals(
        cluster_label="test",
        frequency_week=10,
        avg_duration_min=5,
        variance=1.0,
        complexity=0,  # Should be guarded to 1
        episode_count=30,
    )
    assert compute_roi(signal) == 50.0


def test_roi_low_frequency():
    signal = TaskSignals(
        cluster_label="test",
        frequency_week=0.5,
        avg_duration_min=2,
        variance=0.1,
        complexity=10,
        episode_count=2,
    )
    assert compute_roi(signal) == 0.1
