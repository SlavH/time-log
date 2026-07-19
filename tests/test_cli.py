"""Tests for time-log CLI and database layer."""

import sys
import os
import tempfile
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src import db
from src.cli import format_duration, export_csv, export_json


def get_test_db():
    """Create a temporary database for testing."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return path


def cleanup_db(path):
    """Remove the test database."""
    try:
        os.unlink(path)
        for suffix in ["-wal", "-shm"]:
            try:
                os.unlink(path + suffix)
            except FileNotFoundError:
                pass
    except FileNotFoundError:
        pass


def test_format_duration():
    assert format_duration(0) == "00:00:00"
    assert format_duration(61) == "00:01:01"
    assert format_duration(3661) == "01:01:01"
    assert format_duration(36000) == "10:00:00"
    assert format_duration(None) == "00:00:00"


def test_start_and_stop_task():
    db_path = get_test_db()
    try:
        task = db.start_task("Test task", tags="dev", db_path=db_path)
        assert task["description"] == "Test task"
        assert task["tags"] == "dev"
        assert task["end_time"] is None
        assert task["id"] is not None

        current = db.get_current_task(db_path)
        assert current is not None
        assert current["id"] == task["id"]

        stopped = db.stop_current_task(db_path)
        assert stopped is not None
        assert stopped["end_time"] is not None
        assert stopped["duration_seconds"] >= 0

        current = db.get_current_task(db_path)
        assert current is None
    finally:
        cleanup_db(db_path)


def test_stop_no_task():
    db_path = get_test_db()
    try:
        result = db.stop_current_task(db_path)
        assert result is None
    finally:
        cleanup_db(db_path)


def test_get_today_tasks():
    db_path = get_test_db()
    try:
        db.start_task("Today task", db_path=db_path)
        db.stop_current_task(db_path)
        tasks = db.get_today_tasks(db_path)
        assert len(tasks) >= 1
        assert any(t["description"] == "Today task" for t in tasks)
    finally:
        cleanup_db(db_path)


def test_delete_task():
    db_path = get_test_db()
    try:
        task = db.start_task("Delete me", db_path=db_path)
        task_id = task["id"]
        db.delete_task(task_id, db_path=db_path)
        current = db.get_current_task(db_path)
        assert current is None
    finally:
        cleanup_db(db_path)


def test_get_week_tasks():
    db_path = get_test_db()
    try:
        db.start_task("Week task", db_path=db_path)
        db.stop_current_task(db_path)
        tasks = db.get_week_tasks(db_path)
        assert len(tasks) >= 1
    finally:
        cleanup_db(db_path)


def test_get_month_tasks():
    db_path = get_test_db()
    try:
        db.start_task("Month task", db_path=db_path)
        db.stop_current_task(db_path)
        tasks = db.get_month_tasks(db_path)
        assert len(tasks) >= 1
    finally:
        cleanup_db(db_path)


def test_export_csv():
    tasks = [
        {
            "id": 1,
            "description": "Test task",
            "start_time": "2026-07-19T10:00:00",
            "end_time": "2026-07-19T11:00:00",
            "duration_seconds": 3600,
            "tags": "dev",
        }
    ]
    csv_output = export_csv(tasks)
    assert "Test task" in csv_output
    assert "id,description" in csv_output
    assert "01:00:00" in csv_output


def test_export_json():
    tasks = [
        {
            "id": 1,
            "description": "JSON task",
            "start_time": "2026-07-19T10:00:00",
            "end_time": "2026-07-19T11:00:00",
            "duration_seconds": 3600,
            "tags": "testing",
        }
    ]
    json_output = export_json(tasks)
    data = json.loads(json_output)
    assert len(data) == 1
    assert data[0]["description"] == "JSON task"
    assert data[0]["duration_formatted"] == "01:00:00"


def test_init_schema_creates_table():
    db_path = get_test_db()
    try:
        conn = db.get_connection(db_path)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = [t["name"] for t in tables]
        assert "tasks" in table_names
        conn.close()
    finally:
        cleanup_db(db_path)


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
