"""SQLite database layer for time-log."""

import sqlite3
import os
from datetime import datetime, timedelta
from pathlib import Path


DEFAULT_DB = "activity.db"


def get_db_path(db_path=None):
    """Get the database file path."""
    if db_path:
        return db_path
    return os.environ.get("TIME_LOG_DB", DEFAULT_DB)


def get_connection(db_path=None):
    """Get a SQLite connection with the schema initialized."""
    path = get_db_path(db_path)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    _init_schema(conn)
    return conn


def _init_schema(conn):
    """Create the tasks table if it doesn't exist."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT,
            duration_seconds INTEGER,
            tags TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.commit()


def start_task(description, tags="", db_path=None):
    """Start a new task. Returns the task row."""
    conn = get_connection(db_path)
    now = datetime.utcnow().isoformat()
    cursor = conn.execute(
        "INSERT INTO tasks (description, start_time, tags) VALUES (?, ?, ?)",
        (description, now, tags),
    )
    conn.commit()
    task_id = cursor.lastrowid
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return dict(row)


def stop_current_task(db_path=None):
    """Stop the currently running task. Returns the updated task or None."""
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM tasks WHERE end_time IS NULL ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if not row:
        conn.close()
        return None

    now = datetime.utcnow()
    start = datetime.fromisoformat(row["start_time"])
    duration = int((now - start).total_seconds())

    conn.execute(
        "UPDATE tasks SET end_time = ?, duration_seconds = ? WHERE id = ?",
        (now.isoformat(), duration, row["id"]),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (row["id"],)).fetchone()
    conn.close()
    return dict(updated)


def get_current_task(db_path=None):
    """Get the currently running task, or None."""
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM tasks WHERE end_time IS NULL ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_tasks_for_period(start_date, end_date, db_path=None):
    """Get all tasks within a date range."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT * FROM tasks WHERE start_time >= ? AND start_time <= ? ORDER BY start_time",
        (start_date.isoformat(), end_date.isoformat()),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_today_tasks(db_path=None):
    """Get all tasks for today."""
    today = datetime.utcnow().date()
    start = datetime.combine(today, datetime.min.time())
    end = datetime.combine(today, datetime.max.time())
    return get_tasks_for_period(start, end, db_path)


def get_week_tasks(db_path=None):
    """Get all tasks for the current week."""
    today = datetime.utcnow().date()
    start = today - timedelta(days=today.weekday())
    start = datetime.combine(start, datetime.min.time())
    end = datetime.combine(today, datetime.max.time())
    return get_tasks_for_period(start, end, db_path)


def get_month_tasks(db_path=None):
    """Get all tasks for the current month."""
    today = datetime.utcnow().date()
    start = today.replace(day=1)
    start = datetime.combine(start, datetime.min.time())
    end = datetime.combine(today, datetime.max.time())
    return get_tasks_for_period(start, end, db_path)


def delete_task(task_id, db_path=None):
    """Delete a task by ID."""
    conn = get_connection(db_path)
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
