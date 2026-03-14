from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def get_element_at_position(x: int, y: int) -> str | None:
    try:
        from ApplicationServices import (
            AXUIElementCopyAttributeValue,
            AXUIElementCreateSystemWide,
        )
        from CoreFoundation import CFRelease

        system_wide = AXUIElementCreateSystemWide()
        err, element = system_wide.copyElementAtPosition_error_(
            (float(x), float(y)), None
        )

        if err or element is None:
            return None

        for attr in ("AXTitle", "AXDescription", "AXRoleDescription", "AXValue"):
            try:
                err, value = AXUIElementCopyAttributeValue(element, attr, None)
                if not err and value and str(value).strip():
                    return str(value).strip()[:200]
            except Exception:
                continue

        return None

    except ImportError:
        logger.debug("Accessibility API not available")
        return None
    except Exception:
        logger.debug("Failed to get element at position", exc_info=True)
        return None
