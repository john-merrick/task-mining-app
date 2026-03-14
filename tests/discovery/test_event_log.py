from __future__ import annotations

import time

import pandas as pd
import pytest

from taskmining.db.models import Episode, EpisodeEvent, RawEvent
from taskmining.discovery.event_log import episodes_to_event_log


@pytest.fixture
def episodes_with_events(session, sample_events):
    """Create two episodes from sample_events and link them via EpisodeEvent."""
    now = sample_events[0].timestamp

    # Episode 1: first 15 events (Chrome email segment)
    ep1 = Episode(
        start_time=now,
        end_time=now + 300,
        duration_minutes=5.0,
        primary_application="Google Chrome",
        task_description="Reading email",
        step_count=15,
        cluster_label="email_cluster",
    )
    session.add(ep1)
    session.flush()

    for evt in sample_events[:15]:
        session.add(EpisodeEvent(episode_id=ep1.id, event_id=evt.id))

    # Episode 2: next 15 events (VS Code segment)
    ep2_start = sample_events[15].timestamp
    ep2 = Episode(
        start_time=ep2_start,
        end_time=ep2_start + 600,
        duration_minutes=10.0,
        primary_application="Visual Studio Code",
        task_description="Writing code",
        step_count=15,
        cluster_label="coding_cluster",
    )
    session.add(ep2)
    session.flush()

    for evt in sample_events[15:30]:
        session.add(EpisodeEvent(episode_id=ep2.id, event_id=evt.id))

    session.commit()
    return ep1, ep2


class TestEpisodesToEventLog:
    def test_returns_dataframe_with_expected_columns(self, session, episodes_with_events):
        df = episodes_to_event_log(session)
        assert isinstance(df, pd.DataFrame)
        assert "case:concept:name" in df.columns
        assert "concept:name" in df.columns
        assert "time:timestamp" in df.columns
        assert "event_type" in df.columns

    def test_all_episodes_included(self, session, episodes_with_events):
        ep1, ep2 = episodes_with_events
        df = episodes_to_event_log(session)
        case_ids = df["case:concept:name"].unique()
        assert str(ep1.id) in case_ids
        assert str(ep2.id) in case_ids

    def test_event_count_matches(self, session, episodes_with_events):
        df = episodes_to_event_log(session)
        assert len(df) == 30  # 15 + 15

    def test_filter_by_episode_ids(self, session, episodes_with_events):
        ep1, ep2 = episodes_with_events
        df = episodes_to_event_log(session, episode_ids=[ep1.id])
        case_ids = df["case:concept:name"].unique()
        assert len(case_ids) == 1
        assert str(ep1.id) in case_ids

    def test_filter_by_cluster_label(self, session, episodes_with_events):
        df = episodes_to_event_log(session, cluster_label="coding_cluster")
        case_ids = df["case:concept:name"].unique()
        assert len(case_ids) == 1

    def test_application_abstraction(self, session, episodes_with_events):
        ep1, _ = episodes_with_events
        df = episodes_to_event_log(session, episode_ids=[ep1.id], abstraction="application")
        activities = df["concept:name"].unique()
        assert "Google Chrome" in activities

    def test_detailed_abstraction(self, session, episodes_with_events):
        ep1, _ = episodes_with_events
        df = episodes_to_event_log(session, episode_ids=[ep1.id], abstraction="detailed")
        # Detailed format: "Application: element_description or window_title or event_type"
        for activity in df["concept:name"]:
            assert ":" in activity

    def test_empty_result(self, session):
        df = episodes_to_event_log(session, episode_ids=[99999])
        assert isinstance(df, pd.DataFrame)
        assert df.empty

    def test_no_episodes_returns_empty_dataframe(self, session):
        df = episodes_to_event_log(session)
        assert isinstance(df, pd.DataFrame)
        assert df.empty

    def test_timestamps_are_utc(self, session, episodes_with_events):
        df = episodes_to_event_log(session)
        for ts in df["time:timestamp"]:
            assert ts.tzinfo is not None
