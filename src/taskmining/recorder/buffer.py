from __future__ import annotations

import logging
import threading
import time
from collections import deque
from typing import Any

from sqlalchemy.orm import Session

from taskmining.db.models import RawEvent

logger = logging.getLogger(__name__)

BATCH_SIZE = 500
FLUSH_INTERVAL_SEC = 2.0
MAX_RETRIES = 3
RETRY_BACKOFF_SEC = 0.5


class EventBuffer:
    def __init__(self, session_factory):
        self._buffer: deque[dict[str, Any]] = deque(maxlen=10_000)
        self._session_factory = session_factory
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._flush_thread: threading.Thread | None = None

    def start(self) -> None:
        self._stop_event.clear()
        self._flush_thread = threading.Thread(
            target=self._flush_loop, daemon=True, name="event-buffer-flush"
        )
        self._flush_thread.start()
        logger.info("Event buffer started")

    def stop(self) -> None:
        self._stop_event.set()
        if self._flush_thread:
            self._flush_thread.join(timeout=5.0)
        self._flush_to_db()
        logger.info("Event buffer stopped, final flush complete")

    def add(self, event: dict[str, Any]) -> None:
        needs_flush = False
        with self._lock:
            self._buffer.append(event)
            if len(self._buffer) >= BATCH_SIZE:
                needs_flush = True
        if needs_flush:
            self._flush_to_db()

    def _flush_loop(self) -> None:
        while not self._stop_event.is_set():
            self._stop_event.wait(timeout=FLUSH_INTERVAL_SEC)
            self._flush_to_db()

    def _flush_to_db(self) -> None:
        with self._lock:
            if not self._buffer:
                return
            batch = list(self._buffer)
            self._buffer.clear()

        for attempt in range(MAX_RETRIES):
            try:
                session: Session = self._session_factory()
                try:
                    objects = [
                        RawEvent(
                            timestamp=e["timestamp"],
                            event_type=e["event_type"],
                            application=e.get("application"),
                            window_title=e.get("window_title"),
                            url=e.get("url"),
                            element_description=e.get("element_description"),
                            x=e.get("x"),
                            y=e.get("y"),
                            meta=e.get("meta"),
                        )
                        for e in batch
                    ]
                    session.add_all(objects)
                    session.commit()
                    logger.debug("Flushed %d events to database", len(batch))
                    return
                except Exception:
                    session.rollback()
                    raise
                finally:
                    session.close()
            except Exception:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_BACKOFF_SEC * (attempt + 1))
                    logger.warning("Flush retry %d/%d", attempt + 1, MAX_RETRIES)
                else:
                    logger.error("Failed to flush %d events after %d retries", len(batch), MAX_RETRIES)
                    with self._lock:
                        for e in reversed(batch):
                            self._buffer.appendleft(e)

    @property
    def pending_count(self) -> int:
        with self._lock:
            return len(self._buffer)
