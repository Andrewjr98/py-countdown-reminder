"""Tests for the JSON-backed Store."""

from datetime import datetime, timedelta

from remindr.models import Countdown, Reminder
from remindr.storage import Store


def test_empty_store_returns_empty_lists(tmp_path):
    store = Store(tmp_path / "data.json")
    countdowns, reminders = store.load()
    assert countdowns == []
    assert reminders == []


def test_add_and_load_round_trip(tmp_path):
    store = Store(tmp_path / "data.json")
    cd = Countdown(title="event", target=datetime(2026, 12, 25, 9, 0))
    rem = Reminder(title="walk", interval_seconds=3600)
    store.add_countdown(cd)
    store.add_reminder(rem)

    cds, rems = store.load()
    assert len(cds) == 1 and cds[0].id == cd.id
    assert len(rems) == 1 and rems[0].id == rem.id


def test_remove_by_id(tmp_path):
    store = Store(tmp_path / "data.json")
    cd = Countdown(title="event", target=datetime(2026, 12, 25))
    store.add_countdown(cd)

    assert store.remove(cd.id) is True
    assert store.remove(cd.id) is False  # already gone
    cds, _ = store.load()
    assert cds == []


def test_save_overwrites_atomically(tmp_path):
    """Ensure a second save replaces the first cleanly (no leftover .tmp file)."""
    store = Store(tmp_path / "data.json")
    store.save([Countdown(title="a", target=datetime(2026, 1, 1))], [])
    store.save([Countdown(title="b", target=datetime(2026, 2, 1))], [])

    cds, _ = store.load()
    assert len(cds) == 1
    assert cds[0].title == "b"
    assert not (tmp_path / "data.json.tmp").exists()


def test_creates_parent_directory(tmp_path):
    deep_path = tmp_path / "a" / "b" / "data.json"
    store = Store(deep_path)
    store.save([], [Reminder(title="t", interval_seconds=60)])
    assert deep_path.exists()
