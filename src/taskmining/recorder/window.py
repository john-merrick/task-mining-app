from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

_window_info_cache: dict[str, str | None] = {
    "application": None,
    "window_title": None,
}


def get_active_window() -> dict[str, str | None]:
    try:
        from AppKit import NSWorkspace
        from Quartz import (
            CGWindowListCopyWindowInfo,
            kCGNullWindowID,
            kCGWindowListOptionOnScreenOnly,
        )

        workspace = NSWorkspace.sharedWorkspace()
        active_app_info = workspace.activeApplication()

        if active_app_info:
            app_name = active_app_info.get("NSApplicationName", "")
            pid = active_app_info.get("NSApplicationProcessIdentifier", 0)

            window_title = ""
            window_list = CGWindowListCopyWindowInfo(
                kCGWindowListOptionOnScreenOnly, kCGNullWindowID
            )
            if window_list:
                for window in window_list:
                    owner_pid = window.get("kCGWindowOwnerPID", 0)
                    if owner_pid == pid:
                        title = window.get("kCGWindowName", "")
                        if title:
                            window_title = title
                            break

            _window_info_cache["application"] = app_name
            _window_info_cache["window_title"] = window_title
            return {"application": app_name, "window_title": window_title}

    except ImportError:
        logger.warning("pyobjc not available — window detection disabled")
    except Exception:
        logger.debug("Failed to get active window", exc_info=True)

    return dict(_window_info_cache)


def get_active_app_name() -> str | None:
    info = get_active_window()
    return info.get("application")
