from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from taskmining.api.deps import get_db
from taskmining.api.main import app
from taskmining.db.models import Base, Episode, EpisodeEvent, RawEvent


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db():
        session = factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_db

    # Seed test data
    session = factory()
    now = time.time()

    evt = RawEvent(
        timestamp=now, event_type="click", application="Chrome", window_title="Test"
    )
    session.add(evt)
    session.flush()

    episode = Episode(
        start_time=now,
        end_time=now + 300,
        duration_minutes=5.0,
        primary_application="Chrome",
        task_description="Test task",
        step_count=10,
        cluster_label="test_cluster",
    )
    session.add(episode)
    session.flush()

    session.add(EpisodeEvent(episode_id=episode.id, event_id=evt.id))
    session.commit()
    ep_id = episode.id
    session.close()

    with TestClient(app, raise_server_exceptions=True) as tc:
        yield tc, ep_id

    app.dependency_overrides.clear()


def test_list_episodes(client):
    tc, _ = client
    res = tc.get("/api/episodes")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["task_description"] == "Test task"


def test_get_episode_detail(client):
    tc, ep_id = client
    res = tc.get(f"/api/episodes/{ep_id}")
    assert res.status_code == 200
    data = res.json()
    assert data["task_description"] == "Test task"
    assert len(data["events"]) == 1


def test_get_episode_not_found(client):
    tc, _ = client
    res = tc.get("/api/episodes/9999")
    assert res.status_code == 404
