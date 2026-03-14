from __future__ import annotations

import time

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from taskmining.db.models import Base, RawEvent


@pytest.fixture
def engine():
    eng = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(eng)
    return eng


@pytest.fixture
def session(engine):
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    sess = Session()
    yield sess
    sess.close()


@pytest.fixture
def sample_events(session) -> list[RawEvent]:
    """Create a realistic set of events spanning a work session.

    Produces 3 clear segments split by >90s gaps:
      Segment 1: Chrome email (15 events, ~5min)
      Segment 2: VS Code coding (15 events, ~10min)
      Segment 3: Slack chat (5 events, ~1min)
    """
    t = time.time() - 3600
    events = []

    # Segment 1: Email in Chrome (15 events, 20s apart = 280s total)
    for i in range(10):
        events.append(RawEvent(
            timestamp=t,
            event_type="click" if i % 2 == 0 else "keystroke",
            application="Google Chrome",
            window_title="Gmail - Inbox",
            url="https://mail.google.com",
            element_description="Message item" if i % 2 == 0 else None,
            x=500 + i * 10,
            y=300,
        ))
        t += 20

    # Still Chrome, still within 90s — same segment
    for i in range(5):
        events.append(RawEvent(
            timestamp=t,
            event_type="click",
            application="Google Chrome",
            window_title="Gmail - Compose",
            url="https://mail.google.com",
            x=600,
            y=400,
        ))
        t += 20

    # GAP: 120s (exceeds 90s threshold)
    t += 120

    # Segment 2: Coding in VS Code (15 events, 40s apart)
    for i in range(15):
        events.append(RawEvent(
            timestamp=t,
            event_type="keystroke" if i % 3 != 0 else "click",
            application="Visual Studio Code",
            window_title="main.py — project",
            element_description="Editor" if i % 3 == 0 else None,
            x=800,
            y=500,
        ))
        t += 40

    # GAP: 120s (exceeds 90s threshold)
    t += 120

    # Segment 3: Slack (5 events, 15s apart)
    for i in range(5):
        events.append(RawEvent(
            timestamp=t,
            event_type="click" if i == 0 else "keystroke",
            application="Slack",
            window_title="#general",
            x=300,
            y=200,
        ))
        t += 15

    session.add_all(events)
    session.commit()
    return events
