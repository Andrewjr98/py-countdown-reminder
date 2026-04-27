"""JSON-backed storage for countdowns and reminders.

The store lives at ~/.remindr/data.json by default. Override with
the REMINDR_DATA_PATH env var (handy for tests).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List, Tuple

from .models import Countdown, Reminder


def default_data_path() -> Path:
    override = os.environ.get("REMINDR_DATA_PATH")
    if override:
        return Path(override)
    return Path.home() / ".remindr" / "data.json"


class Store:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else default_data_path()

    # ---- low level ----
    def _read_raw(self) -> dict:
        if not self.path.exists():
            return {"countdowns": [], "reminders": []}
        with self.path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _write_raw(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # write to a temp file then rename - avoids half-written files
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        tmp.replace(self.path)

    # ---- public api ----
    def load(self) -> Tuple[List[Countdown], List[Reminder]]:
        raw = self._read_raw()
        countdowns = [Countdown.from_dict(c) for c in raw.get("countdowns", [])]
        reminders = [Reminder.from_dict(r) for r in raw.get("reminders", [])]
        return countdowns, reminders

    def save(self, countdowns: List[Countdown], reminders: List[Reminder]) -> None:
        self._write_raw(
            {
                "countdowns": [c.to_dict() for c in countdowns],
                "reminders": [r.to_dict() for r in reminders],
            }
        )

    def add_countdown(self, countdown: Countdown) -> None:
        countdowns, reminders = self.load()
        countdowns.append(countdown)
        self.save(countdowns, reminders)

    def add_reminder(self, reminder: Reminder) -> None:
        countdowns, reminders = self.load()
        reminders.append(reminder)
        self.save(countdowns, reminders)

    def remove(self, item_id: str) -> bool:
        """Remove a countdown or reminder by id. Returns True if found."""
        countdowns, reminders = self.load()
        before = len(countdowns) + len(reminders)
        countdowns = [c for c in countdowns if c.id != item_id]
        reminders = [r for r in reminders if r.id != item_id]
        after = len(countdowns) + len(reminders)
        if after == before:
            return False
        self.save(countdowns, reminders)
        return True
