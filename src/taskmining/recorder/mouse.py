from __future__ import annotations

import json
import logging
import time

from taskmining.config import settings
from taskmining.recorder.accessibility import get_element_at_position
from taskmining.recorder.browser import get_browser_url
from taskmining.recorder.privacy import should_block_app
from taskmining.recorder.window import get_active_window

logger = logging.getLogger(__name__)

SCROLL_BATCH_MS = 500


class MouseRecorder:
    def __init__(self, event_buffer):
        self._buffer = event_buffer
        self._listener = None
        self._last_scroll_time: float = 0.0
        self._scroll_count: int = 0

    def start(self) -> None:
        from pynput.mouse import Button, Listener

        def on_click(x, y, button, pressed):
            if not pressed:
                return
            try:
                ts = time.time()
                window_info = get_active_window()

                if should_block_app(window_info.get("application")):
                    return

                element = get_element_at_position(int(x), int(y))
                url = get_browser_url(window_info.get("application"))

                self._buffer.add({
                    "timestamp": ts,
                    "event_type": "click",
                    "application": window_info.get("application"),
                    "window_title": window_info.get("window_title"),
                    "url": url,
                    "element_description": element,
                    "x": int(x),
                    "y": int(y),
                    "meta": json.dumps({"button": str(button)}),
                })
            except Exception:
                logger.debug("Mouse click event error", exc_info=True)

        def on_scroll(x, y, dx, dy):
            try:
                ts = time.time()

                if (ts - self._last_scroll_time) * 1000 < SCROLL_BATCH_MS:
                    self._scroll_count += 1
                    return

                if self._scroll_count > 0:
                    self._flush_scroll(x, y)

                self._last_scroll_time = ts
                self._scroll_count = 1
            except Exception:
                logger.debug("Mouse scroll event error", exc_info=True)

        self._listener = Listener(on_click=on_click, on_scroll=on_scroll)
        self._listener.start()
        logger.info("Mouse recorder started")

    def stop(self) -> None:
        if self._listener:
            self._listener.stop()
            logger.info("Mouse recorder stopped")

    def _flush_scroll(self, x: int, y: int) -> None:
        window_info = get_active_window()
        if should_block_app(window_info.get("application")):
            return

        self._buffer.add({
            "timestamp": self._last_scroll_time,
            "event_type": "scroll",
            "application": window_info.get("application"),
            "window_title": window_info.get("window_title"),
            "x": int(x),
            "y": int(y),
            "meta": json.dumps({"scroll_events": self._scroll_count}),
        })
        self._scroll_count = 0
