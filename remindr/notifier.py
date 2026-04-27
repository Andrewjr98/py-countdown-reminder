"""Desktop notification helpers.

Uses `plyer` for cross-platform OS notifications. Falls back to printing
to the console if plyer isn't installed or fails (e.g. running headless).
"""

from __future__ import annotations

import sys


def notify(title: str, message: str, app_name: str = "Remindr") -> None:
    """Show a desktop notification. Always prints to stdout as a fallback."""
    print(f"[notify] {title}: {message}")
    try:
        from plyer import notification  # type: ignore

        notification.notify(
            title=title,
            message=message,
            app_name=app_name,
            timeout=8,
        )
    except Exception as e:  # noqa: BLE001 - plyer can raise many things
        # We don't want a notification failure to crash the scheduler.
        print(f"[notify] (desktop popup unavailable: {e})", file=sys.stderr)
