from __future__ import annotations

import logging
import os
import signal
import sys
import threading
import time
from pathlib import Path

from taskmining.config import settings
from taskmining.db.engine import get_engine, get_session_factory, init_db
from taskmining.recorder.buffer import EventBuffer
from taskmining.recorder.keyboard import KeyboardRecorder
from taskmining.recorder.mouse import MouseRecorder
from taskmining.recorder.screenshot import ScreenshotCapture

logger = logging.getLogger(__name__)


class RecorderDaemon:
    def __init__(self):
        self._engine = get_engine()
        self._session_factory = get_session_factory(self._engine)
        self._buffer = EventBuffer(self._session_factory)
        self._keyboard = KeyboardRecorder(self._buffer)
        self._mouse = MouseRecorder(self._buffer)
        self._screenshot = ScreenshotCapture(
            settings.resolved_screenshot_dir,
            settings.screenshot_interval_sec,
            self._buffer,
        )
        self._running = threading.Event()

    def start(self) -> None:
        init_db(self._engine)
        self._write_pid()
        self._register_signals()
        self._running.set()

        logger.info("Starting recorder daemon (PID=%d)", os.getpid())

        self._buffer.start()

        try:
            self._keyboard.start()
        except Exception:
            logger.error("Keyboard recording failed to start (Input Monitoring permission needed?)", exc_info=True)

        try:
            self._mouse.start()
        except Exception:
            logger.error("Mouse recording failed to start (Input Monitoring permission needed?)", exc_info=True)

        try:
            self._screenshot.start()
        except Exception:
            logger.warning("Screenshot capture failed to start (Screen Recording permission needed?)", exc_info=True)

        logger.info("Recorder daemon running — press Ctrl+C to stop")

        try:
            while self._running.is_set():
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def stop(self) -> None:
        if not self._running.is_set():
            return
        self._running.clear()

        logger.info("Stopping recorder daemon...")
        self._screenshot.stop()
        self._mouse.stop()
        self._keyboard.stop()
        self._buffer.stop()
        self._remove_pid()
        logger.info("Recorder daemon stopped")

    def _write_pid(self) -> None:
        pid_path = settings.resolved_pid_file
        pid_path.parent.mkdir(parents=True, exist_ok=True)
        pid_path.write_text(str(os.getpid()))

    def _remove_pid(self) -> None:
        pid_path = settings.resolved_pid_file
        if pid_path.exists():
            pid_path.unlink()

    def _register_signals(self) -> None:
        def handle_signal(signum, frame):
            logger.info("Received signal %d", signum)
            self.stop()
            sys.exit(0)

        signal.signal(signal.SIGTERM, handle_signal)
        signal.signal(signal.SIGINT, handle_signal)


def run_recorder() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )
    daemon = RecorderDaemon()
    daemon.start()
