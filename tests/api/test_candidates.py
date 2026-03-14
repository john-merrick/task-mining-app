from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from taskmining.api.deps import get_db
from taskmining.api.main import app
from taskmining.db.models import AutomationCandidate, Base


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

    candidate = AutomationCandidate(
        episode_cluster="email_processing",
        frequency_week=12.5,
        avg_duration_min=8.0,
        variance=1.2,
        complexity=3.0,
        roi_score=33.33,
        rank=1,
        updated_at=now,
    )
    session.add(candidate)

    candidate2 = AutomationCandidate(
        episode_cluster="report_generation",
        frequency_week=5.0,
        avg_duration_min=15.0,
        variance=2.5,
        complexity=6.0,
        roi_score=12.5,
        rank=2,
        updated_at=now,
    )
    session.add(candidate2)
    session.commit()
    session.close()

    with TestClient(app, raise_server_exceptions=True) as tc:
        yield tc

    app.dependency_overrides.clear()


class TestListCandidates:
    def test_returns_all_candidates(self, client):
        res = client.get("/api/candidates")
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 2

    def test_candidates_ordered_by_rank(self, client):
        res = client.get("/api/candidates")
        data = res.json()
        assert data[0]["rank"] == 1
        assert data[1]["rank"] == 2

    def test_response_schema(self, client):
        res = client.get("/api/candidates")
        data = res.json()
        item = data[0]
        assert "id" in item
        assert "episode_cluster" in item
        assert "frequency_week" in item
        assert "avg_duration_min" in item
        assert "variance" in item
        assert "complexity" in item
        assert "roi_score" in item
        assert "rank" in item

    def test_filter_by_min_roi(self, client):
        res = client.get("/api/candidates", params={"min_roi": 20.0})
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 1
        assert data[0]["episode_cluster"] == "email_processing"

    def test_filter_by_application(self, client):
        res = client.get("/api/candidates", params={"application": "email"})
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 1
        assert data[0]["episode_cluster"] == "email_processing"

    def test_pagination_limit(self, client):
        res = client.get("/api/candidates", params={"limit": 1})
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 1

    def test_pagination_offset(self, client):
        res = client.get("/api/candidates", params={"offset": 1})
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 1
        assert data[0]["rank"] == 2

    def test_empty_result_with_high_roi_filter(self, client):
        res = client.get("/api/candidates", params={"min_roi": 999.0})
        assert res.status_code == 200
        assert res.json() == []


class TestRefreshCandidates:
    def test_refresh_returns_200(self, client):
        res = client.post("/api/candidates/refresh")
        assert res.status_code == 200
        assert isinstance(res.json(), list)

    def test_refresh_with_lookback_days(self, client):
        res = client.post("/api/candidates/refresh", params={"lookback_days": 7})
        assert res.status_code == 200
        assert isinstance(res.json(), list)
