"""Tests for fetcher.py failure handling, using a fake client (no real network calls)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import httpx
import pytest

from app import fetcher


def test_fetch_raises_after_repeated_failures(monkeypatch):
    def broken_get(*args, **kwargs):
        raise httpx.ConnectError("simulated network failure")

    monkeypatch.setattr(fetcher._client, "get", broken_get)
    monkeypatch.setattr(fetcher.time, "sleep", lambda _: None)  # skip real waiting in tests

    with pytest.raises(fetcher.FetchError):
        fetcher.fetch_jobs()


def test_fetch_succeeds_with_valid_response(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"jobs": [{"title": "X", "company_name": "Y", "url": "https://example.com"}]}

    monkeypatch.setattr(fetcher._client, "get", lambda *a, **k: FakeResponse())
    monkeypatch.setattr(fetcher.time, "sleep", lambda _: None)

    result = fetcher.fetch_jobs()
    assert result["jobs"][0]["title"] == "X"


def test_pacing_enforces_minimum_interval(monkeypatch):
    """Two calls back-to-back should trigger a sleep for the pacing floor."""
    sleep_calls = []
    monkeypatch.setattr(fetcher.time, "sleep", lambda seconds: sleep_calls.append(seconds))
    monkeypatch.setattr(fetcher, "_last_request_at", fetcher.time.monotonic())

    fetcher._pace()

    assert len(sleep_calls) == 1
    assert sleep_calls[0] <= fetcher.MIN_INTERVAL_SECONDS
