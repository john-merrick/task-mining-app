from __future__ import annotations

from taskmining.config import settings


def should_block_app(app_name: str | None) -> bool:
    if not app_name:
        return False
    return app_name.lower() in [a.lower() for a in settings.blocked_apps]


def anonymise_keystroke(key_str: str) -> str:
    safe_keys = {
        "Key.enter", "Key.tab", "Key.escape", "Key.backspace", "Key.delete",
        "Key.space", "Key.up", "Key.down", "Key.left", "Key.right",
        "Key.home", "Key.end", "Key.page_up", "Key.page_down",
        "Key.shift", "Key.shift_r", "Key.ctrl", "Key.ctrl_r",
        "Key.alt", "Key.alt_r", "Key.cmd", "Key.cmd_r",
        "Key.caps_lock", "Key.f1", "Key.f2", "Key.f3", "Key.f4",
        "Key.f5", "Key.f6", "Key.f7", "Key.f8", "Key.f9",
        "Key.f10", "Key.f11", "Key.f12",
    }
    if key_str in safe_keys:
        return key_str
    return "*"
