from __future__ import annotations

from collections.abc import Generator

from sqlalchemy.orm import Session

from taskmining.db.engine import get_engine, get_session_factory

_session_factory = None


def get_db() -> Generator[Session, None, None]:
    global _session_factory
    if _session_factory is None:
        _session_factory = get_session_factory(get_engine())

    session = _session_factory()
    try:
        yield session
    finally:
        session.close()
