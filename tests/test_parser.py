"""
A small number of meaningful tests, per assessment requirement #11.

We test parser.parse_jobs() directly with hand-built dicts rather than
hitting the network, so tests are fast and deterministic.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.parser import parse_jobs


def test_successful_parsing():
    raw = {
        "jobs": [
            {
                "title": "Backend Engineer",
                "company_name": "Acme",
                "url": "https://example.com/1",
                "candidate_required_location": "Remote",
                "description": "<p>Build things.</p>",
            }
        ]
    }
    jobs = parse_jobs(raw)
    assert len(jobs) == 1
    assert jobs[0].title == "Backend Engineer"
    assert jobs[0].company == "Acme"
    assert jobs[0].description == "Build things."


def test_missing_required_field_is_skipped():
    raw = {
        "jobs": [
            {"title": "No company here", "url": "https://example.com/2"},  # missing company_name
            {
                "title": "Valid Job",
                "company_name": "Acme",
                "url": "https://example.com/3",
            },
        ]
    }
    jobs = parse_jobs(raw)
    assert len(jobs) == 1
    assert jobs[0].title == "Valid Job"


def test_empty_response():
    assert parse_jobs({}) == []
    assert parse_jobs({"jobs": []}) == []


def test_none_response():
    assert parse_jobs(None) == []
