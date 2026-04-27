"""Scheduler loop - watches storage and fires desktop notifications.

This is intentionally a single-threaded polling loop instead of a
proper cron/APScheduler setup. For personal-use granularity (minutes)
that's plenty, and it keeps the dependency footprint tiny.
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Callable, Optional

from .notifier import notify
from .storage import Store


def check_once(
    store: Store,
    notify_fn: Callable[[str, str], None] = notify,
    now: Optional[datetime] = None,
) -> int:
    """Fire any due reminders / arrived countdowns. Returns count fired."""
    now = now or datetime.now()
    countdowns, reminders = store.load()
    fired = 0

    for r in reminders:
        if r.is_due(now):
            notify_fn("Reminder", r.title)
            r.last_fired = now
            fired += 1

    for c in countdowns:
        if c.is_past(now) and not c.notified:
            notify_fn("Countdown done", f"{c.title} - it's time!")
            c.notified = True
            fired += 1

    if fired:
        store.save(countdowns, reminders)
    return fired


def run_forever(store: Store, poll_seconds: int = 30) -> None:
    """Block forever, checking every `poll_seconds`. Ctrl-C to stop."""
    print(f"Remindr scheduler started (poll every {poll_seconds}s). Ctrl-C to stop.")
    try:
        while True:
            check_once(store)
            time.sleep(poll_seconds)
    except KeyboardInterrupt:
        print("\nScheduler stopped.")
