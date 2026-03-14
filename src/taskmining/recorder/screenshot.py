from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)


class ScreenshotCapture:
    def __init__(self, screenshot_dir: Path, interval_sec: int, event_buffer):
        self._dir = screenshot_dir
        self._interval = interval_sec
        self._buffer = event_buffer
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._capture_loop, daemon=True, name="screenshot-capture"
        )
        self._thread.start()
        logger.info("Screenshot capture started (interval=%ds)", self._interval)

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5.0)

    def _capture_loop(self) -> None:
        try:
            import mss
        except ImportError:
            logger.warning("mss not available — screenshot capture disabled")
            return

        with mss.mss() as sct:
            while not self._stop_event.is_set():
                self._stop_event.wait(timeout=self._interval)
                if self._stop_event.is_set():
                    break
                try:
                    ts = time.time()
                    filename = f"screenshot_{int(ts * 1000)}.jpg"
                    filepath = self._dir / filename

                    monitor = sct.monitors[1]
                    img = sct.grab(monitor)

                    from PIL import Image
                    pil_img = Image.frombytes("RGB", img.size, img.bgra, "raw", "BGRX")
                    pil_img.save(str(filepath), "JPEG", quality=60)

                    self._buffer.add({
                        "timestamp": ts,
                        "event_type": "screenshot",
                        "application": None,
                        "window_title": None,
                        "meta": json.dumps({"filename": filename}),
                    })
                    logger.debug("Screenshot saved: %s", filename)
                except Exception:
                    logger.debug("Screenshot capture failed", exc_info=True)
