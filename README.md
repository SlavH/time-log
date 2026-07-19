# time-log

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Deps-zero-brightgreen.svg)]()

SQLite-backed activity logger for freelancers and small teams. Track your time with a simple CLI. Zero external dependencies.

## Features

- **Start/stop timers** — Track task durations with simple commands
- **Daily/weekly/monthly reports** — See where your time goes
- **Date range queries** — Query any custom time period
- **CSV & JSON export** — Export reports for spreadsheets or APIs
- **Tag support** — Categorize tasks with custom tags
- **Zero dependencies** — Uses only Python stdlib (`sqlite3`, `datetime`, `csv`, `json`)
- **SQLite storage** — Reliable, portable, single-file database

## Installation

```bash
pip install time-log
```

Or from source:

```bash
git clone https://github.com/SlavH/time-log.git
cd time-log
pip install -e .
```

## Usage

### Start a task

```bash
time-log start "Working on feature X"
time-log start "Code review" --tags review frontend
```

### Stop the current task

```bash
time-log stop
```

### Check status

```bash
time-log status
```

Output:
```
Running: Working on feature X
  ID: 42
  Started: 2026-07-19T10:30:00
  Elapsed: 01:23:45

Today: 5 task(s), 06:30:00 total
```

### Generate reports

```bash
# Today's tasks
time-log report --today

# This week
time-log report --week

# This month
time-log report --month

# Custom date range
time-log report --range 2026-07-01..2026-07-15
```

### Export data

```bash
# CSV export
time-log report --today --format csv > report.csv

# JSON export
time-log report --week --format json > report.json
```

## Database

time-log stores all data in `activity.db` in the current directory. Set the `TIME_LOG_DB` environment variable to use a different path.

Schema:
```sql
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    description TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT,
    duration_seconds INTEGER,
    tags TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

## License

MIT License - see [LICENSE](LICENSE) for details.
