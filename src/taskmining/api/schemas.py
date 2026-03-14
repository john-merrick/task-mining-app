from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, computed_field


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: float
    event_type: str
    application: str | None = None
    window_title: str | None = None
    url: str | None = None
    element_description: str | None = None
    x: int | None = None
    y: int | None = None

    @computed_field
    @property
    def datetime(self) -> str:
        return datetime.fromtimestamp(self.timestamp, tz=timezone.utc).isoformat()


class EpisodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start_time: float
    end_time: float
    duration_minutes: float
    primary_application: str | None = None
    task_description: str | None = None
    step_count: int
    cluster_label: str | None = None

    @computed_field
    @property
    def start_datetime(self) -> str:
        return datetime.fromtimestamp(self.start_time, tz=timezone.utc).isoformat()

    @computed_field
    @property
    def end_datetime(self) -> str:
        return datetime.fromtimestamp(self.end_time, tz=timezone.utc).isoformat()


class EpisodeDetailOut(EpisodeOut):
    events: list[EventOut] = []


class CandidateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    episode_cluster: str
    frequency_week: float
    avg_duration_min: float
    variance: float
    complexity: float
    roi_score: float
    rank: int


class ProcessModelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    miner_type: str
    svg_data: str | None = None
    created_at: float

    @computed_field
    @property
    def created_datetime(self) -> str:
        return datetime.fromtimestamp(self.created_at, tz=timezone.utc).isoformat()


class RecorderStatusOut(BaseModel):
    running: bool
    pid: int | None = None


class ProcessingRequestIn(BaseModel):
    days_back: int = 1
    skip_embeddings: bool = False
    skip_labelling: bool = False


class DiscoverRequestIn(BaseModel):
    cluster_label: str | None = None
    episode_ids: list[int] | None = None
    miner_type: str = "inductive"
    abstraction: str = "application"
    name: str = "Process Model"


class PaginatedResponse(BaseModel):
    items: list
    total: int
    limit: int
    offset: int


class StatsOut(BaseModel):
    total_events: int
    total_episodes: int
    total_candidates: int
    recorder_running: bool
    events_today: int
    episodes_today: int
    top_candidate: CandidateOut | None = None
