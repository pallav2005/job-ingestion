"""
Database: plain sqlite3, no ORM.

Raw sqlite3 is used instead of SQLAlchemy so every query is visible
and explainable as-is - there's no generated SQL to reason about.
"""

import sqlite3
import os
import tempfile
from pathlib import Path

from app.models import Job

# Vercel Functions deploy application files read-only. SQLite can still support
# this demo when it uses the function's writable temporary directory, but that
# data is intentionally ephemeral between cold starts/deployments.
DB_PATH = (
    Path(tempfile.gettempdir()) / "jobs.db"
    if os.getenv("VERCEL")
    else Path(__file__).parent.parent / "jobs.db"
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT,
    url TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    description TEXT
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(SCHEMA)


def save_jobs(jobs: list[Job]) -> int:
    """
    Insert jobs, skipping ones we already have (by URL).
    Returns the number of NEW rows inserted.
    """
    inserted = 0
    with get_connection() as conn:
        for job in jobs:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO jobs (title, company, location, url, source, description)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (job.title, job.company, job.location, job.url, job.source, job.description),
            )
            if cursor.rowcount:
                inserted += 1
    return inserted


def get_all_jobs() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()
