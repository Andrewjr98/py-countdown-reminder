"""Populate the local store with a sample countdown + reminder.

Run from the repo root after `pip install -e .`:

    python examples/seed.py

This writes to whatever store path remindr is configured to use
(default: ~/.remindr/data.json, or the REMINDR_DATA_PATH env var).
"""

from datetime import datetime

from remindr.models import Countdown, Reminder
from remindr.storage import Store


def main() -> None:
    store = Store()
    store.add_countdown(
        Countdown(title="New Year's Eve 2026", target=datetime(2026, 12, 31, 23, 59))
    )
    store.add_reminder(
        Reminder(title="Drink water", interval_seconds=2 * 3600)  # every 2h
    )
    print(f"Seeded sample data at {store.path}")
    print("Run `remindr list` to see it.")


if __name__ == "__main__":
    main()
