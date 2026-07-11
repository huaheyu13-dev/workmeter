"""
Background tracker loop. Polls the frontmost app every
`poll_interval_seconds`, classifies it against config.json, and logs
seconds to the local SQLite database.

Can be run two ways:
  - Standalone:      python3 -m tracker.main
  - Embedded:         from tracker.main import run; run(stop_event, pause_event)
    (this is what app.py / the menu bar app does, in a background thread)

Config is re-read from disk on every poll, so changes made from the
dashboard's settings panel take effect within one poll interval --
no restart needed.
"""

import json
import os
import sys
import time
import threading
from datetime import datetime

# Make sure the project root is importable whether this is run as
# `python3 -m tracker.main` or directly as `python3 tracker/main.py`
# (the latter is what launchd uses).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker import storage
from tracker import classify as classify_mod
from tracker import paths


def load_config():
    with open(paths.ensure_user_config()) as f:
        return json.load(f)


def get_backend():
    if sys.platform == "darwin":
        from tracker import activity_mac as backend
        return backend
    raise SystemExit(
        "This tracker currently only supports macOS. "
        "See README.md for notes on adding Windows/Linux support."
    )


def poll_once(config, backend, db_path):
    """Do a single poll: check idle, classify frontmost app, log seconds."""
    idle_threshold = config.get("idle_threshold_seconds", 120)
    idle = backend.get_idle_seconds()
    if idle >= idle_threshold:
        return None

    app = backend.get_frontmost_app()
    label = classify_mod.classify(app, backend.get_browser_url, backend.get_domain, config)
    if label:
        today = datetime.now().strftime("%Y-%m-%d")
        storage.add_seconds(today, label, config.get("poll_interval_seconds", 5), db_path)
    return label


def run(stop_event=None, pause_event=None):
    """
    Main loop. Runs until stop_event is set (or forever if no stop_event
    is given, e.g. when run standalone with Ctrl+C).

    While pause_event is set, the loop keeps running (so it notices when
    it's unpaused) but doesn't log any time.
    """
    stop_event = stop_event or threading.Event()
    pause_event = pause_event or threading.Event()

    backend = get_backend()
    db_path = storage.init_db()
    print(f"workmeter tracker started. Logging to {db_path}")

    while not stop_event.is_set():
        try:
            config = load_config()  # re-read every loop so changes apply live
            poll = config.get("poll_interval_seconds", 5)
            if not pause_event.is_set():
                poll_once(config, backend, db_path)
            stop_event.wait(poll)
        except Exception as e:
            # Never let a transient AppleScript hiccup kill the daemon.
            print(f"[warn] {e}")
            stop_event.wait(5)


def main():
    """CLI entry point: python3 -m tracker.main"""
    config = load_config()
    print(f"Polling every {config.get('poll_interval_seconds', 5)}s. Ctrl+C to stop.\n")
    try:
        run()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
