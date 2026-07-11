"""
SQLite storage for tracked time. One row per (date, label), incremented
as the tracker polls. Everything lives locally at ~/.workmeter/data.db
by default -- nothing leaves the machine.
"""

import sqlite3
import os
from datetime import datetime, timedelta
from contextlib import contextmanager

DEFAULT_DB_PATH = os.path.expanduser("~/.workmeter/data.db")


def init_db(db_path=DEFAULT_DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activity (
                date  TEXT NOT NULL,
                label TEXT NOT NULL,
                seconds INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (date, label)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT
            )
            """
        )
    return db_path


@contextmanager
def _connect(db_path=DEFAULT_DB_PATH):
    conn = sqlite3.connect(db_path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def add_seconds(date_str, label, seconds, db_path=DEFAULT_DB_PATH):
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO activity (date, label, seconds) VALUES (?, ?, ?)
            ON CONFLICT(date, label) DO UPDATE SET seconds = seconds + excluded.seconds
            """,
            (date_str, label, int(seconds)),
        )


def get_day_breakdown(date_str, db_path=DEFAULT_DB_PATH):
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT label, seconds FROM activity WHERE date = ? ORDER BY seconds DESC",
            (date_str,),
        ).fetchall()
    return [{"label": r[0], "seconds": r[1]} for r in rows]


def get_day_total(date_str, db_path=DEFAULT_DB_PATH):
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(seconds), 0) FROM activity WHERE date = ?",
            (date_str,),
        ).fetchone()
    return row[0] if row else 0


def get_range_totals(start_date, end_date, db_path=DEFAULT_DB_PATH):
    """Returns {date_str: total_seconds} for every day in [start_date, end_date]."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT date, SUM(seconds) FROM activity
            WHERE date >= ? AND date <= ?
            GROUP BY date
            """,
            (start_date, end_date),
        ).fetchall()
    totals = {r[0]: r[1] for r in rows}
    out = {}
    d = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    while d <= end:
        key = d.strftime("%Y-%m-%d")
        out[key] = totals.get(key, 0)
        d += timedelta(days=1)
    return out


def get_setting(key, default=None, db_path=DEFAULT_DB_PATH):
    with _connect(db_path) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(key, value, db_path=DEFAULT_DB_PATH):
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
