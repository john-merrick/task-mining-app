from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from taskmining.config import settings
from taskmining.db.models import Base


def _set_wal_mode(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def get_engine(db_url: str | None = None) -> Engine:
    url = db_url or settings.db_url
    engine = create_engine(url, echo=False, pool_pre_ping=True)
    event.listen(engine, "connect", _set_wal_mode)
    return engine


def get_session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    if engine is None:
        engine = get_engine()
    return sessionmaker(bind=engine, expire_on_commit=False)


def init_db(engine: Engine | None = None) -> None:
    if engine is None:
        engine = get_engine()
        db_path = settings.resolved_db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
