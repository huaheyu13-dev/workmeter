"""
Local dashboard server. Serves static/index.html and a small JSON API
reading from the same SQLite database the tracker writes to, plus
endpoints to manage the tracked-apps/tracked-domains whitelist and the
daily goal directly from the browser (no manual config.json editing).

Run standalone with:  python3 dashboard.py
Or imported and started in a background thread by app.py.
Then open http://localhost:8787
"""

import json
import os
import sys
from datetime import datetime, timedelta

from flask import Flask, jsonify, request, send_from_directory

from tracker import storage
from tracker import paths

STATIC_DIR = paths.static_dir()


def load_config():
    with open(paths.ensure_user_config()) as f:
        return json.load(f)


def write_config(config):
    with open(paths.ensure_user_config(), "w") as f:
        json.dump(config, f, indent=2)


def get_running_apps():
    if sys.platform == "darwin":
        from tracker import activity_mac
        return activity_mac.get_running_apps()
    return []


def create_app():
    app = Flask(__name__, static_folder=STATIC_DIR)
    storage.init_db()

    @app.route("/")
    def index():
        return send_from_directory(STATIC_DIR, "index.html")

    @app.route("/api/today")
    def api_today():
        config = load_config()
        today = datetime.now().strftime("%Y-%m-%d")
        breakdown = storage.get_day_breakdown(today)
        total = sum(row["seconds"] for row in breakdown)
        return jsonify(
            {
                "date": today,
                "total_seconds": total,
                "goal_hours": config.get("goal_hours", 4),
                "breakdown": breakdown,
            }
        )

    @app.route("/api/history")
    def api_history():
        days = int(request.args.get("days", 7))
        end = datetime.now()
        start = end - timedelta(days=days - 1)
        totals = storage.get_range_totals(
            start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        )
        out = [{"date": d, "seconds": s} for d, s in sorted(totals.items())]
        return jsonify(out)

    @app.route("/api/goal", methods=["POST"])
    def api_set_goal():
        data = request.get_json(force=True)
        goal_hours = float(data.get("goal_hours", 4))
        goal_hours = max(0.5, min(16, goal_hours))
        config = load_config()
        config["goal_hours"] = goal_hours
        write_config(config)
        return jsonify({"goal_hours": goal_hours})

    @app.route("/api/config")
    def api_get_config():
        config = load_config()
        return jsonify(
            {
                "tracked_apps": config.get("tracked_apps", []),
                "tracked_domains": config.get("tracked_domains", []),
                "browser_apps": config.get("browser_apps", []),
                "goal_hours": config.get("goal_hours", 4),
            }
        )

    @app.route("/api/config", methods=["POST"])
    def api_set_config():
        """
        Body: {"tracked_apps": [...]} and/or {"tracked_domains": [...]}
        Replaces whichever lists are provided; leaves others untouched.
        Values are de-duplicated and blanks are dropped.
        """
        data = request.get_json(force=True)
        config = load_config()

        for key in ("tracked_apps", "tracked_domains"):
            if key in data:
                cleaned = []
                for v in data[key]:
                    v = str(v).strip()
                    if v and v not in cleaned:
                        cleaned.append(v)
                config[key] = cleaned

        write_config(config)
        return jsonify(
            {
                "tracked_apps": config.get("tracked_apps", []),
                "tracked_domains": config.get("tracked_domains", []),
            }
        )

    @app.route("/api/running_apps")
    def api_running_apps():
        apps = get_running_apps()
        return jsonify(sorted(apps))

    return app


app = create_app()


def run_server(host="127.0.0.1", port=8787):
    """Used by app.py to run the dashboard in a background thread."""
    app.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    print("Dashboard running at http://localhost:8787")
    run_server()
