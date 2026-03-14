from __future__ import annotations

from sqlalchemy import (
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class RawEvent(Base):
    __tablename__ = "raw_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(Float, nullable=False, index=True)
    event_type = Column(Text, nullable=False, index=True)
    application = Column(Text, nullable=True)
    window_title = Column(Text, nullable=True)
    url = Column(Text, nullable=True)
    element_description = Column(Text, nullable=True)
    x = Column(Integer, nullable=True)
    y = Column(Integer, nullable=True)
    meta = Column(Text, nullable=True)  # JSON blob

    __table_args__ = (
        Index("ix_raw_events_app_ts", "application", "timestamp"),
    )


class Episode(Base):
    __tablename__ = "episodes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    start_time = Column(Float, nullable=False, index=True)
    end_time = Column(Float, nullable=False)
    duration_minutes = Column(Float, nullable=False)
    primary_application = Column(Text, nullable=True)
    task_description = Column(Text, nullable=True)
    step_count = Column(Integer, nullable=False, default=0)
    cluster_label = Column(Text, nullable=True)
    embedding = Column(LargeBinary, nullable=True)

    events = relationship("EpisodeEvent", back_populates="episode", cascade="all, delete-orphan")


class EpisodeEvent(Base):
    __tablename__ = "episode_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    episode_id = Column(Integer, ForeignKey("episodes.id", ondelete="CASCADE"), nullable=False)
    event_id = Column(Integer, ForeignKey("raw_events.id", ondelete="CASCADE"), nullable=False)

    episode = relationship("Episode", back_populates="events")

    __table_args__ = (
        Index("ix_episode_events_episode", "episode_id"),
        Index("ix_episode_events_event", "event_id"),
    )


class AutomationCandidate(Base):
    __tablename__ = "automation_candidates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    episode_cluster = Column(Text, nullable=False)
    frequency_week = Column(Float, nullable=False, default=0.0)
    avg_duration_min = Column(Float, nullable=False, default=0.0)
    variance = Column(Float, nullable=False, default=0.0)
    complexity = Column(Float, nullable=False, default=0.0)
    roi_score = Column(Float, nullable=False, default=0.0)
    rank = Column(Integer, nullable=False, default=0)
    updated_at = Column(Float, nullable=False)


class ProcessModel(Base):
    __tablename__ = "process_models"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(Text, nullable=False)
    miner_type = Column(Text, nullable=False)
    svg_data = Column(Text, nullable=True)
    petri_net = Column(LargeBinary, nullable=True)
    created_at = Column(Float, nullable=False)
