"""
Parser: turns raw source data into a list of validated Job objects.

Validation and normalization live here rather than in a separate file
because it's one short pass over the data - splitting it into its own
module would be an abstraction with no real benefit (requirement #7:
avoid unnecessary structure).
"""

import logging
import re

from app.models import Job

logger = logging.getLogger("parser")

REQUIRED_FIELDS = ("title", "company_name", "url")


def parse_jobs(raw_data: dict) -> list[Job]:
    """
    Convert Remotive's raw API response into normalized Job objects.

    Any record missing a required field is skipped and logged rather
    than raising - one bad record should never take down the whole
    batch (requirement #3: resilience).
    """
    if not raw_data:
        logger.warning("Empty response from source")
        return []

    raw_jobs = raw_data.get("jobs", [])
    if not raw_jobs:
        logger.info("Source returned zero jobs")
        return []

    jobs = []
    for raw in raw_jobs:
        missing = [f for f in REQUIRED_FIELDS if not raw.get(f)]
        if missing:
            logger.warning("Skipping job, missing fields %s: %s", missing, raw.get("id"))
            continue

        jobs.append(
            Job(
                title=raw["title"].strip(),
                company=raw["company_name"].strip(),
                url=raw["url"].strip(),
                location=(raw.get("candidate_required_location") or "").strip() or None,
                source="remotive",
                description=_clean_description(raw.get("description")),
            )
        )

    return jobs


def _clean_description(raw_html: str | None) -> str | None:
    """Remotive descriptions are HTML; we just trim to a short plain-text preview."""
    if not raw_html:
        return None

    text = re.sub("<[^<]+?>", "", raw_html)  # strip tags, no need for a full HTML parser here
    text = " ".join(text.split())
    return text[:300]
