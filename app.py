"""
One-command launcher: runs the tracker and the dashboard together in
background threads, and shows a macOS menu bar icon so you never need
to look at a terminal window again.

Run with:  python3 app.py

Requires `rumps` (in requirements.txt). macOS only.
"""

import sys
import threading
import webbrowser
from datetime import datetime

if sys.platform != "darwin":
    raise SystemExit("app.py is macOS-only (it uses rumps for the menu bar icon).")

import rumps

from tracker import storage
from tracker import main as tracker_main
import dashboard

DASHBOARD_URL = "http://localhost:8787"


class WorkMeterApp(rumps.App):
    def __init__(self):
        super().__init__("Work Meter", title="🕒 --", quit_button=None)

        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.db_path = storage.init_db()

        self.status_item = rumps.MenuItem("Loading…")
        self.pause_item = rumps.MenuItem("Pause tracking", callback=self.toggle_pause)

        self.menu = [
            self.status_item,
            None,  # separator
            rumps.MenuItem("Open Dashboard", callback=self.open_dashboard),
            self.pause_item,
            None,  # separator
            rumps.MenuItem("Quit", callback=self.quit_app),
        ]

        self._start_background_threads()

        self.timer = rumps.Timer(self.refresh, 15)
        self.timer.start()
        self.refresh(None)

    def _start_background_threads(self):
        tracker_thread = threading.Thread(
            target=tracker_main.run,
            args=(self.stop_event, self.pause_event),
            daemon=True,
        )
        tracker_thread.start()

        dashboard_thread = threading.Thread(
            target=dashboard.run_server,
            daemon=True,
        )
        dashboard_thread.start()

    def open_dashboard(self, _sender):
        webbrowser.open(DASHBOARD_URL)

    def toggle_pause(self, sender):
        if self.pause_event.is_set():
            self.pause_event.clear()
            sender.title = "Pause tracking"
        else:
            self.pause_event.set()
            sender.title = "Resume tracking"
        self.refresh(None)

    def refresh(self, _sender):
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            total_seconds = storage.get_day_total(today, self.db_path)
            config = tracker_main.load_config()
            goal_hours = config.get("goal_hours", 4)
            hours = total_seconds / 3600

            icon = "⏸" if self.pause_event.is_set() else "🕒"
            self.title = f"{icon} {hours:.1f}h"
            self.status_item.title = f"Today: {hours:.1f}h / {goal_hours:.1f}h goal"
        except Exception as e:
            self.status_item.title = f"Error: {e}"

    def quit_app(self, _sender):
        self.stop_event.set()
        rumps.quit_application()


if __name__ == "__main__":
    WorkMeterApp().run()
