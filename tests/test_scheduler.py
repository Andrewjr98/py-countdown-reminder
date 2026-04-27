"""Tests for the scheduler's check_once function."""

from datetime import datetime, timedelta

from remindr.models import Countdown, Reminder
from remindr.scheduler import check_once
from remindr.storage import Store


def test_check_fires_due_interval_reminder(tmp_path):
    store = Store(tmp_path / "data.json")
    store.add_reminder(Reminder(title="hydrate", interval_seconds=60))
    fired_calls = []

    def fake_notify(title, message):
        fired_calls.append((title, message))

    fired = check_once(store, notify_fn=fake_notify, now=datetime(2026, 1, 1, 12, 0))
    assert fired == 1
    assert fired_calls == [("Reminder", "hydrate")]

    # last_fired should now be set, so the next call shouldn't refire immediately
    second = check_once(
        store, notify_fn=fake_notify, now=datetime(2026, 1, 1, 12, 0, 30)
    )
    assert second == 0


def test_check_fires_arrived_countdown_only_once(tmp_path):
    store = Store(tmp_path / "data.json")
    target = datetime(2026, 1, 1, 12, 0)
    store.add_countdown(Countdown(title="launch", target=target))
    seen = []

    def fake_notify(title, message):
        seen.append((title, message))

    after = target + timedelta(minutes=5)
    assert check_once(store, notify_fn=fake_notify, now=after) == 1
    # second pass: already notified, shouldn't fire again
    assert check_once(store, notify_fn=fake_notify, now=after) == 0
    assert len(seen) == 1


def test_check_does_nothing_when_nothing_due(tmp_path):
    store = Store(tmp_path / "data.json")
    store.add_countdown(
        Countdown(title="future", target=datetime(2030, 1, 1))
    )
    store.add_reminder(
        Reminder(
            title="every 10m",
            interval_seconds=600,
            last_fired=datetime(2026, 1, 1, 12, 0),
        )
    )
    assert check_once(
        store, notify_fn=lambda *_: None, now=datetime(2026, 1, 1, 12, 1)
    ) == 0
