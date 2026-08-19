"""Tests for database.py, using a temp SQLite file so we never touch the real jobs.db."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app import database
from app.models import Job


def test_save_jobs_dedupes_by_url(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()

    job = Job(title="Backend Engineer", company="Acme", url="https://example.com/1")

    first_run = database.save_jobs([job])
    second_run = database.save_jobs([job])  # same URL again

    assert first_run == 1
    assert second_run == 0  # already exists, INSERT OR IGNORE skips it

    all_jobs = database.get_all_jobs()
    assert len(all_jobs) == 1


def test_get_all_jobs_empty_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "empty.db")
    database.init_db()

    assert database.get_all_jobs() == []
