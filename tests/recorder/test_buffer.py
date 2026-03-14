from __future__ import annotations

import time

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from taskmining.db.models import Base, RawEvent
from taskmining.recorder.buffer import EventBuffer


def make_event(ts: float | None = None) -> dict:
    return {
        "timestamp": ts or time.time(),
        "event_type": "click",
        "application": "TestApp",
        "window_title": "Test Window",
        "url": None,
        "element_description": None,
        "x": 100,
        "y": 200,
        "meta": None,
    }


def test_flush_on_stop():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    buf = EventBuffer(factory)
    buf.start()

    for _ in range(10):
        buf.add(make_event())

    buf.stop()

    session = factory()
    count = session.query(func.count(RawEvent.id)).scalar()
    assert count == 10
    session.close()


def test_batch_size_trigger():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    buf = EventBuffer(factory)
    # Don't start the flush thread — only batch-size triggers
    for i in range(500):
        buf.add(make_event())

    # The 500th event should have triggered a flush
    session = factory()
    count = session.query(func.count(RawEvent.id)).scalar()
    assert count == 500
    assert buf.pending_count == 0
    session.close()


def test_empty_buffer_flush():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    buf = EventBuffer(factory)
    buf.start()
    buf.stop()  # Should not crash on empty buffer

    session = factory()
    count = session.query(func.count(RawEvent.id)).scalar()
    assert count == 0
    session.close()
