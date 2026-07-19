#!/usr/bin/env python3
"""time-log: SQLite-backed activity logger for freelancers and small teams."""

import argparse
import csv
import io
import json
import os
import sys
from datetime import datetime, timedelta

from src import db


def format_duration(seconds):
    """Format seconds into HH:MM:SS."""
    if seconds is None:
        return "00:00:00"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def cmd_start(args):
    """Handle the start command."""
    tags = ",".join(args.tags) if args.tags else ""
    task = db.start_task(args.description, tags=tags)
    print(f"Started: {task['description']}")
    print(f"  ID: {task['id']}")
    print(f"  Started at: {task['start_time']}")


def cmd_stop(args):
    """Handle the stop command."""
    task = db.stop_current_task()
    if not task:
        print("No running task to stop.")
        sys.exit(1)
    duration = format_duration(task["duration_seconds"])
    print(f"Stopped: {task['description']}")
    print(f"  Duration: {duration}")
    print(f"  Started: {task['start_time']}")
    print(f"  Ended: {task['end_time']}")


def cmd_status(args):
    """Handle the status command."""
    current = db.get_current_task()
    today = db.get_today_tasks()

    if current:
        elapsed = (datetime.utcnow() - datetime.fromisoformat(current["start_time"])).total_seconds()
        print(f"Running: {current['description']}")
        print(f"  ID: {current['id']}")
        print(f"  Started: {current['start_time']}")
        print(f"  Elapsed: {format_duration(int(elapsed))}")
    else:
        print("No task currently running.")

    total_seconds = sum(t["duration_seconds"] or 0 for t in today)
    print(f"\nToday: {len(today)} task(s), {format_duration(total_seconds)} total")


def parse_date_range(date_range_str):
    """Parse a date range string like 2026-07-01..2026-07-15."""
    parts = date_range_str.split("..")
    if len(parts) != 2:
        print(f"Invalid date range: {date_range_str}. Use format: YYYY-MM-DD..YYYY-MM-DD")
        sys.exit(1)
    try:
        start = datetime.fromisoformat(parts[0]).date()
        end = datetime.fromisoformat(parts[1]).date()
        return (
            datetime.combine(start, datetime.min.time()),
            datetime.combine(end, datetime.max.time()),
        )
    except ValueError as e:
        print(f"Invalid date: {e}")
        sys.exit(1)


def get_tasks_for_report(args):
    """Get tasks based on report arguments."""
    if args.range:
        start, end = parse_date_range(args.range)
        return db.get_tasks_for_period(start, end)
    elif args.week:
        return db.get_week_tasks()
    elif args.month:
        return db.get_month_tasks()
    else:
        return db.get_today_tasks()


def export_csv(tasks):
    """Export tasks as CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "description", "start_time", "end_time", "duration", "tags"])
    for t in tasks:
        writer.writerow([
            t["id"],
            t["description"],
            t["start_time"],
            t["end_time"] or "",
            format_duration(t["duration_seconds"]),
            t["tags"] or "",
        ])
    return output.getvalue()


def export_json(tasks):
    """Export tasks as JSON."""
    result = []
    for t in tasks:
        result.append({
            "id": t["id"],
            "description": t["description"],
            "start_time": t["start_time"],
            "end_time": t["end_time"],
            "duration_seconds": t["duration_seconds"],
            "duration_formatted": format_duration(t["duration_seconds"]),
            "tags": t["tags"],
        })
    return json.dumps(result, indent=2)


def cmd_report(args):
    """Handle the report command."""
    tasks = get_tasks_for_report(args)

    if args.format == "csv":
        print(export_csv(tasks))
        return
    elif args.format == "json":
        print(export_json(tasks))
        return

    if not tasks:
        print("No tasks found for the selected period.")
        return

    total_seconds = sum(t["duration_seconds"] or 0 for t in tasks)
    print(f"{'ID':<6} {'Duration':<12} {'Description':<40} {'Start'}")
    print("-" * 80)
    for t in tasks:
        dur = format_duration(t["duration_seconds"])
        desc = t["description"][:38]
        print(f"{t['id']:<6} {dur:<12} {desc:<40} {t['start_time'][:16]}")
    print("-" * 80)
    print(f"{'Total':<6} {format_duration(total_seconds):<12} {len(tasks)} task(s)")


def main():
    parser = argparse.ArgumentParser(
        prog="time-log",
        description="SQLite-backed activity logger for freelancers and small teams",
    )
    subparsers = parser.add_subparsers(dest="command")

    start_parser = subparsers.add_parser("start", help="Start a new task timer")
    start_parser.add_argument("description", help="Task description")
    start_parser.add_argument("--tags", nargs="*", help="Tags for the task")

    subparsers.add_parser("stop", help="Stop the current task")

    subparsers.add_parser("status", help="Show current running task and today's summary")

    report_parser = subparsers.add_parser("report", help="Generate time reports")
    report_parser.add_argument("--today", action="store_true", help="Report for today")
    report_parser.add_argument("--week", action="store_true", help="Report for this week")
    report_parser.add_argument("--month", action="store_true", help="Report for this month")
    report_parser.add_argument("--range", help="Date range: YYYY-MM-DD..YYYY-MM-DD")
    report_parser.add_argument(
        "--format", choices=["text", "csv", "json"], default="text",
        help="Output format"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    commands = {
        "start": cmd_start,
        "stop": cmd_stop,
        "status": cmd_status,
        "report": cmd_report,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
