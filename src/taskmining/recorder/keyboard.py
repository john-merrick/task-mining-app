from __future__ import annotations

import json
import logging
import time

from taskmining.config import settings
from taskmining.recorder.privacy import anonymise_keystroke, should_block_app
from taskmining.recorder.window import get_active_window

logger = logging.getLogger(__name__)


class KeyboardRecorder:
    def __init__(self, event_buffer):
        self._buffer = event_buffer
        self._listener = None
        self._keystroke_batch: list[str] = []
        self._batch_start: float = 0.0
        self._batch_window_ms = 200

    def start(self) -> None:
        from pynput.keyboard import Key, Listener

        def on_press(key):
            try:
                ts = time.time()
                window_info = get_active_window()

                if should_block_app(window_info.get("application")):
                    return

                key_str = str(key).replace("'", "")
                if hasattr(key, "name"):
                    key_str = f"Key.{key.name}"

                if settings.anonymise_keystrokes:
                    key_str = anonymise_keystroke(key_str)

                special_keys = {k for k in dir(Key) if not k.startswith("_")}
                is_special = hasattr(key, "name")

                if is_special:
                    self._flush_keystroke_batch(window_info)
                    self._buffer.add({
                        "timestamp": ts,
                        "event_type": "keystroke",
                        "application": window_info.get("application"),
                        "window_title": window_info.get("window_title"),
                        "meta": json.dumps({"key": key_str, "special": True}),
                    })
                else:
                    if not self._keystroke_batch:
                        self._batch_start = ts
                    self._keystroke_batch.append(key_str)

                    if (ts - self._batch_start) * 1000 >= self._batch_window_ms:
                        self._flush_keystroke_batch(window_info)

            except Exception:
                logger.debug("Keyboard event error", exc_info=True)

        self._listener = Listener(on_press=on_press)
        self._listener.start()
        logger.info("Keyboard recorder started")

    def stop(self) -> None:
        if self._listener:
            self._listener.stop()
            self._flush_keystroke_batch(get_active_window())
            logger.info("Keyboard recorder stopped")

    def _flush_keystroke_batch(self, window_info: dict) -> None:
        if not self._keystroke_batch:
            return
        self._buffer.add({
            "timestamp": self._batch_start,
            "event_type": "keystroke",
            "application": window_info.get("application"),
            "window_title": window_info.get("window_title"),
            "meta": json.dumps({
                "keys": self._keystroke_batch,
                "count": len(self._keystroke_batch),
                "special": False,
            }),
        })
        self._keystroke_batch = []
        self._batch_start = 0.0
