# remindr

> A small Python CLI that tracks countdowns and recurring reminders, then nudges you with native desktop notifications.

[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-brightgreen.svg)](tests/)

I built this because I wanted a single tool that does two things I kept needing: tell me how long until something (a deadline, a birthday, a flight) and nag me about recurring stuff (drink water, stretch, take vitamins) without opening yet another app.

## Features

- **Countdowns** — track one-off events down to the minute.
- **Recurring reminders** — fire either on an interval (`every 2h`) or at a daily time (`at 09:00`).
- **Native desktop notifications** — via [`plyer`](https://github.com/kivy/plyer), works on macOS, Linux, and Windows.
- **Persistent storage** — JSON file at `~/.remindr/data.json`, atomic writes so a crash mid-save can't corrupt it.
- **Tested** — pytest suite covering models, storage round-trips, and the scheduler.
- **Zero database** — single dependency, ~400 lines of Python.

## Install

Clone and install in editable mode so the `remindr` command lands on your `PATH`:

```bash
git clone https://github.com/Andrewjr98/py-countdown-reminder.git
cd py-countdown-reminder
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

## Usage

### Add a countdown

```bash
remindr add countdown "My birthday" --date 2026-09-15
remindr add countdown "Flight to NYC" --date 2026-06-01 --time 14:30
```

### Add a reminder

```bash
remindr add reminder "Drink water" --every 2h
remindr add reminder "Take vitamins" --at 09:00
remindr add reminder "Stand up" --every 45m
```

Supported `--every` units: `s`, `m`, `h`, `d`.

### See what you've got

```bash
remindr list
```

```
Countdowns:
  a1b2c3d4  My birthday               2026-09-15 00:00  (142d 11h 23m)
  e5f6g7h8  Flight to NYC             2026-06-01 14:30  (35d 2h 30m)
Reminders:
  i9j0k1l2  Drink water               every 2h            last: 2026-04-26 13:00
  m3n4o5p6  Take vitamins             daily at 09:00      last: 2026-04-26 09:00
```

### Run the scheduler

This is the daemon mode — it polls every 30 seconds and fires desktop notifications when things are due.

```bash
remindr run                # default: poll every 30s
remindr run --poll 60      # poll every minute
```

Leave it running in a terminal tab, or set it up as a background service (see **Running on startup** below).

### One-shot check

If you don't want a long-running process, run `show` periodically (e.g. via cron) — it fires anything that's due right now and prints the list:

```bash
remindr show
```

### Remove an item

```bash
remindr remove a1b2c3d4
```

## Running on startup

**macOS (launchd)** — drop a `~/Library/LaunchAgents/com.andrew.remindr.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>           <string>com.andrew.remindr</string>
    <key>ProgramArguments</key><array>
        <string>/path/to/.venv/bin/remindr</string>
        <string>run</string>
    </array>
    <key>RunAtLoad</key>       <true/>
    <key>KeepAlive</key>       <true/>
</dict>
</plist>
```

Then `launchctl load ~/Library/LaunchAgents/com.andrew.remindr.plist`.

**Linux (systemd user unit)** — `~/.config/systemd/user/remindr.service`:

```ini
[Unit]
Description=Remindr scheduler
After=graphical-session.target

[Service]
ExecStart=%h/path/to/.venv/bin/remindr run
Restart=on-failure

[Install]
WantedBy=default.target
```

Then `systemctl --user enable --now remindr`.

**Windows** — Task Scheduler, action: start `remindr run`.

## Project layout

```
py-countdown-reminder/
├── remindr/
│   ├── __init__.py
│   ├── __main__.py        # `python -m remindr`
│   ├── cli.py             # argparse subcommands
│   ├── models.py          # Countdown, Reminder dataclasses
│   ├── storage.py         # atomic JSON store
│   ├── notifier.py        # plyer wrapper with console fallback
│   └── scheduler.py       # check_once / run_forever loop
├── tests/                 # pytest suite
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── README.md
└── LICENSE
```

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Design notes

A few things I deliberately kept simple:

- **JSON, not SQLite.** This is single-user, single-machine. SQLite would be overkill and adds friction (migrations, locks). The store does atomic writes (write-tmp-then-rename) so a power loss can't corrupt the file.
- **Polling, not cron.** A `while True: sleep(30)` loop is plenty of granularity for "drink water every 2h" and avoids platform-specific scheduling. If I ever need second-precision firing I'll swap in [APScheduler](https://github.com/agronholm/apscheduler).
- **`plyer` for notifications.** It hides macOS/Linux/Windows differences. When it can't find a backend (e.g. SSH session, headless container) we fall back to printing.
- **Dataclasses.** The Reminder/Countdown models are dataclasses with `to_dict`/`from_dict` for serialization — readable, immutable-ish, and easy to extend.

## Roadmap

- [ ] Snooze (`remindr snooze <id> --for 30m`)
- [ ] Recurring countdowns (yearly birthdays auto-roll over)
- [ ] Tags / categories
- [ ] TUI (`textual` or `rich`) for a nicer `list` view
- [ ] iCal / Google Calendar import for countdowns

## License

MIT — see [LICENSE](LICENSE).
