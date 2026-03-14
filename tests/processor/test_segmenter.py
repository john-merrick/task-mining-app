from taskmining.processor.segmenter import get_primary_application, segment_events


def test_segment_by_time_gap(session, sample_events):
    start_ts = sample_events[0].timestamp - 1
    end_ts = sample_events[-1].timestamp + 1

    segments = segment_events(session, start_ts, end_ts, gap_threshold_sec=90)

    # Should get 3 segments: email, coding, slack
    assert len(segments) == 3

    # First segment: email events
    apps = {e.application for e in segments[0]}
    assert "Google Chrome" in apps

    # Second segment: coding
    apps = {e.application for e in segments[1]}
    assert "Visual Studio Code" in apps

    # Third segment: slack
    apps = {e.application for e in segments[2]}
    assert "Slack" in apps


def test_segment_empty_range(session):
    segments = segment_events(session, 0, 1)
    assert segments == []


def test_get_primary_application(sample_events):
    assert get_primary_application(sample_events[:15]) == "Google Chrome"
    assert get_primary_application(sample_events[15:30]) == "Visual Studio Code"
    assert get_primary_application([]) is None
