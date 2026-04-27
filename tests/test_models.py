"""Unit tests for Countdown and Reminder dataclasses."""

from datetime import datetime, timedelta

import pytest

from remindr.models import Countdown, Reminder


# --- Countdown -------------------------------------------------------------

def test_countdown_future_remaining():
    now = datetime(2026, 1, 1, 12, 0, 0)
    target = now + timedelta(days=3, hours=4, minutes=30)
    c = Countdown(title="exam", target=target)
    delta = c.time_remaining(now=now)
    assert delta == timedelta(days=3, hours=4, minutes=30)
    assert not c.is_past(now=now)
    assert "3d" in c.human_remaining(now=now)


def test_countdown_past():
    now = datetime(2026, 1, 1, 12, 0, 0)
    c = Countdown(title="last week", target=now - timedelta(days=7))
    assert c.is_past(now=now)
    assert c.human_remaining(now=now) == "now / past"


def test_countdown_round_trip():
    c = Countdown(title="trip", target=datetime(2026, 6, 15, 9, 0))
    restored = Countdown.from_dict(c.to_dict())
    assert restored.id == c.id
    assert restored.title == c.title
    assert restored.target == c.target
    assert restored.notified == c.notified


# --- Reminder --------------------------------------------------------------

def test_reminder_requires_one_schedule():
    with pytest.raises(ValueError):
        Reminder(title="empty")
    with pytest.raises(ValueError):
        Reminder(title="both", interval_seconds=60, daily_time="09:00")


def test_reminder_invalid_daily_time():
    with pytest.raises(ValueError):
        Reminder(title="bad", daily_time="25:99")


def test_interval_reminder_due_first_time():
    r = Reminder(title="water", interval_seconds=3600)
    assert r.is_due(now=datetime(2026, 1, 1, 12, 0))


def test_interval_reminder_not_due_yet():
    now = datetime(2026, 1, 1, 12, 0)
    r = Reminder(title="water", interval_seconds=3600, last_fired=now - timedelta(minutes=10))
    assert not r.is_due(now=now)


def test_interval_reminder_due_after_interval():
    now = datetime(2026, 1, 1, 12, 0)
    r = Reminder(title="water", interval_seconds=3600, last_fired=now - timedelta(hours=2))
    assert r.is_due(now=now)


def test_daily_reminder_before_target_time():
    now = datetime(2026, 1, 1, 8, 0)  # before 09:00
    r = Reminder(title="stretch", daily_time="09:00")
    assert not r.is_due(now=now)


def test_daily_reminder_after_target_time_not_yet_fired():
    now = datetime(2026, 1, 1, 9, 30)
    r = Reminder(title="stretch", daily_time="09:00")
    assert r.is_due(now=now)


def test_daily_reminder_already_fired_today():
    now = datetime(2026, 1, 1, 15, 0)
    r = Reminder(
        title="stretch",
        daily_time="09:00",
        last_fired=datetime(2026, 1, 1, 9, 5),
    )
    assert not r.is_due(now=now)


def test_daily_reminder_fires_again_next_day():
    now = datetime(2026, 1, 2, 9, 30)
    r = Reminder(
        title="stretch",
        daily_time="09:00",
        last_fired=datetime(2026, 1, 1, 9, 5),
    )
    assert r.is_due(now=now)


def test_reminder_round_trip():
    r = Reminder(title="hydrate", interval_seconds=7200, last_fired=datetime(2026, 4, 1, 8, 0))
    restored = Reminder.from_dict(r.to_dict())
    assert restored.id == r.id
    assert restored.title == r.title
    assert restored.interval_seconds == 7200
    assert restored.last_fired == r.last_fired
