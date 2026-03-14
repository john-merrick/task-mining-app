from __future__ import annotations

import logging
import subprocess

logger = logging.getLogger(__name__)

_url_cache: dict[str, str | None] = {}

_BROWSER_SCRIPTS: dict[str, str] = {
    "Google Chrome": 'tell application "Google Chrome" to get URL of active tab of front window',
    "Google Chrome Canary": 'tell application "Google Chrome Canary" to get URL of active tab of front window',
    "Chromium": 'tell application "Chromium" to get URL of active tab of front window',
    "Safari": 'tell application "Safari" to get URL of current tab of front window',
    "Arc": 'tell application "Arc" to get URL of active tab of front window',
}


def get_browser_url(app_name: str | None) -> str | None:
    if not app_name or app_name not in _BROWSER_SCRIPTS:
        return None

    try:
        result = subprocess.run(
            ["osascript", "-e", _BROWSER_SCRIPTS[app_name]],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0 and result.stdout.strip():
            url = result.stdout.strip()
            _url_cache[app_name] = url
            return url
    except subprocess.TimeoutExpired:
        logger.debug("AppleScript timeout for %s", app_name)
    except Exception:
        logger.debug("Failed to get URL for %s", app_name, exc_info=True)

    return _url_cache.get(app_name)
