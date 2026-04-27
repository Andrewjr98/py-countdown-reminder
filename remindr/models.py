"""Data models for countdowns and reminders.

Both items share a common shape so they can live in the same JSON store.
Using dataclasses keeps things simple and gives us free __init__/__repr__.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import Optional


def _new_id() -> str:
    """Short unique id - 8 hex chars is plenty for personal use."""
    return uuid.uuid4().hex[:8]


@dataclass
class Countdown:
    """A one-time event we're counting down to (e.g. a birthday, a deadline)."""

    title: str
    target: datetime
    id: str = field(default_factory=_new_id)
    notified: bool = False  # set True once we've fired the "it's here!" notification

    def time_remaining(self, now: Optional[datetime] = None) -> timedelta:
        now = now or datetime.now()
        return self.target - now

    def is_past(self, now: Optional[datetime] = None) -> bool:
        return self.time_remaining(now).total_seconds() <= 0

    def human_remaining(self, now: Optional[datetime] = None) -> str:
        delta = self.time_remaining(now)
        seconds = int(delta.total_seconds())
        if seconds <= 0:
            return "now / past"
        days, rem = divmod(seconds, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, _ = divmod(rem, 60)
        parts = []
        if days:
            parts.append(f"{days}d")
        if hours:
            parts.append(f"{hours}h")
        if minutes or not parts:
            parts.append(f"{minutes}m")
        return " ".join(parts)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["target"] = self.target.isoformat()
        d["_kind"] = "countdown"
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Countdown":
        return cls(
            id=data["id"],
            title=data["title"],
            target=datetime.fromisoformat(data["target"]),
            notified=data.get("notified", False),
        )


@dataclass
class Reminder:
    """A recurring reminder.

    Two flavors:
      - interval: fires every N seconds (e.g. drink water every 2h)
      - daily:    fires once per day at HH:MM (e.g. stretch at 09:00)
    """

    title: str
    # exactly one of these two should be set
    interval_seconds: Optional[int] = None
    daily_time: Optional[str] = None  # "HH:MM" 24-hour
    last_fired: Optional[datetime] = None
    id: str = field(default_factory=_new_id)

    def __post_init__(self):
        if self.interval_seconds is None and self.daily_time is None:
            raise ValueError("Reminder needs interval_seconds or daily_time")
        if self.interval_seconds is not None and self.daily_time is not None:
            raise ValueError("Reminder can't have both interval and daily time")
        if self.daily_time is not None:
            # validate format early
            datetime.strptime(self.daily_time, "%H:%M")

    def is_due(self, now: Optional[datetime] = None) -> bool:
        now = now or datetime.now()
        if self.interval_seconds is not None:
            if self.last_fired is None:
                return True
            return (now - self.last_fired).total_seconds() >= self.interval_seconds
        # daily
        target_h, target_m = map(int, self.daily_time.split(":"))
        target_today = now.replace(
            hour=target_h, minute=target_m, second=0, microsecond=0
        )
        if now < target_today:
            return False
        # we're past today's target time - have we already fired today?
        if self.last_fired and self.last_fired.date() == now.date():
            return False
        return True

    def cadence_label(self) -> str:
        if self.interval_seconds is not None:
            secs = self.interval_seconds
            if secs % 3600 == 0:
                return f"every {secs // 3600}h"
            if secs % 60 == 0:
                return f"every {secs // 60}m"
            return f"every {secs}s"
        return f"daily at {self.daily_time}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["last_fired"] = self.last_fired.isoformat() if self.last_fired else None
        d["_kind"] = "reminder"
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Reminder":
        last = data.get("last_fired")
        return cls(
            id=data["id"],
            title=data["title"],
            interval_seconds=data.get("interval_seconds"),
            daily_time=data.get("daily_time"),
            last_fired=datetime.fromisoformat(last) if last else None,
        )
