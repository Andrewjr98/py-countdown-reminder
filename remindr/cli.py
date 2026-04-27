"""Command-line interface for Remindr.

Subcommands:
    add countdown TITLE --date YYYY-MM-DD [--time HH:MM]
    add reminder  TITLE (--every DURATION | --at HH:MM)
    list
    show          # one-shot: fire any due notifications, print upcoming
    run           # start scheduler loop
    remove ID
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from typing import List

from . import __version__
from .models import Countdown, Reminder
from .scheduler import check_once, run_forever
from .storage import Store


# --- helpers ---------------------------------------------------------------

DURATION_RE = re.compile(r"^(\d+)\s*([smhd])$", re.IGNORECASE)


def parse_duration(s: str) -> int:
    """Parse '2h', '30m', '45s', '1d' -> seconds."""
    m = DURATION_RE.match(s.strip())
    if not m:
        raise argparse.ArgumentTypeError(
            f"bad duration {s!r}; expected like '2h', '30m', '45s', '1d'"
        )
    n, unit = int(m.group(1)), m.group(2).lower()
    return n * {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]


def parse_target_datetime(date_str: str, time_str: str | None) -> datetime:
    if time_str:
        return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    return datetime.strptime(date_str, "%Y-%m-%d")


# --- command handlers ------------------------------------------------------

def cmd_add_countdown(args: argparse.Namespace, store: Store) -> int:
    target = parse_target_datetime(args.date, args.time)
    cd = Countdown(title=args.title, target=target)
    store.add_countdown(cd)
    print(f"added countdown {cd.id}: {cd.title} -> {target.isoformat()}")
    return 0


def cmd_add_reminder(args: argparse.Namespace, store: Store) -> int:
    if args.every and args.at:
        print("error: pass --every OR --at, not both", file=sys.stderr)
        return 2
    if not args.every and not args.at:
        print("error: pass --every or --at", file=sys.stderr)
        return 2
    if args.every:
        rem = Reminder(title=args.title, interval_seconds=parse_duration(args.every))
    else:
        rem = Reminder(title=args.title, daily_time=args.at)
    store.add_reminder(rem)
    print(f"added reminder {rem.id}: {rem.title} ({rem.cadence_label()})")
    return 0


def cmd_list(_: argparse.Namespace, store: Store) -> int:
    countdowns, reminders = store.load()
    if not countdowns and not reminders:
        print("nothing tracked yet. try `remindr add countdown ...` "
              "or `remindr add reminder ...`")
        return 0

    if countdowns:
        print("Countdowns:")
        # sort soonest first; past items at the bottom
        sorted_cds = sorted(
            countdowns, key=lambda c: (c.is_past(), c.target)
        )
        for c in sorted_cds:
            tag = "PAST" if c.is_past() else c.human_remaining()
            print(f"  {c.id}  {c.title:<30}  {c.target:%Y-%m-%d %H:%M}  ({tag})")

    if reminders:
        print("Reminders:")
        for r in reminders:
            last = r.last_fired.strftime("%Y-%m-%d %H:%M") if r.last_fired else "never"
            print(f"  {r.id}  {r.title:<30}  {r.cadence_label():<18}  last: {last}")
    return 0


def cmd_remove(args: argparse.Namespace, store: Store) -> int:
    if store.remove(args.id):
        print(f"removed {args.id}")
        return 0
    print(f"no item with id {args.id}", file=sys.stderr)
    return 1


def cmd_show(_: argparse.Namespace, store: Store) -> int:
    fired = check_once(store)
    print(f"fired {fired} notification(s)")
    return cmd_list(_, store)


def cmd_run(args: argparse.Namespace, store: Store) -> int:
    run_forever(store, poll_seconds=args.poll)
    return 0


# --- parser construction ---------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="remindr",
        description="Track countdowns and recurring reminders with desktop notifications.",
    )
    p.add_argument("--version", action="version", version=f"remindr {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    # add
    add = sub.add_parser("add", help="add a countdown or reminder")
    add_sub = add.add_subparsers(dest="kind", required=True)

    add_cd = add_sub.add_parser("countdown", help="add a countdown")
    add_cd.add_argument("title")
    add_cd.add_argument("--date", required=True, help="YYYY-MM-DD")
    add_cd.add_argument("--time", help="HH:MM (optional, defaults to 00:00)")
    add_cd.set_defaults(func=cmd_add_countdown)

    add_r = add_sub.add_parser("reminder", help="add a recurring reminder")
    add_r.add_argument("title")
    add_r.add_argument("--every", help="interval like 2h, 30m, 45s, 1d")
    add_r.add_argument("--at", help="daily HH:MM (24h)")
    add_r.set_defaults(func=cmd_add_reminder)

    # list
    ls = sub.add_parser("list", help="list everything")
    ls.set_defaults(func=cmd_list)

    # show
    sh = sub.add_parser("show", help="fire due notifications + list everything")
    sh.set_defaults(func=cmd_show)

    # remove
    rm = sub.add_parser("remove", help="remove by id")
    rm.add_argument("id")
    rm.set_defaults(func=cmd_remove)

    # run
    run = sub.add_parser("run", help="start scheduler (blocks)")
    run.add_argument("--poll", type=int, default=30, help="seconds between checks")
    run.set_defaults(func=cmd_run)

    return p


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    store = Store()
    return args.func(args, store)


if __name__ == "__main__":
    sys.exit(main())
