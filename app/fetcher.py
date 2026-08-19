"""
Fetcher: talks to the source over HTTP.

This is intentionally the ONLY file that knows about network details
(session, timeouts, retries, headers, pacing). Everything downstream
just deals with plain Python data - that separation is what makes it
possible to swap the source later without touching parsing/storage
code.

SESSION / IDENTITY: we reuse a single httpx.Client (one real TCP/TLS
session, one consistent identity) rather than opening a fresh
connection per call. That's the honest version of "session
management" for a source that doesn't require login - see DESIGN.md
for how this concept extends to harder targets.

PACING: MIN_INTERVAL_SECONDS enforces a floor between requests even
if the caller asks for jobs repeatedly in a loop, so this client
can't hammer the source by accident.
"""

import logging
import time

import httpx

logger = logging.getLogger("fetcher")

REMOTIVE_URL = "https://remotive.com/api/remote-jobs"

# A real client identifies itself; we do the same, honestly - this is
# not evasion, it's just a truthful User-Agent so the request isn't
# dropped for looking like nothing at all.
HEADERS = {"User-Agent": "job-ingestion-demo/1.0 (assessment project; contact: n/a)"}

REQUEST_TIMEOUT = 10  # seconds
MAX_RETRIES = 2
RETRY_BACKOFF_SECONDS = 1.5
MIN_INTERVAL_SECONDS = 1.0  # floor between requests, regardless of caller behavior

_client = httpx.Client(headers=HEADERS, timeout=REQUEST_TIMEOUT)
_last_request_at = 0.0


class FetchError(Exception):
    """Raised when the source cannot be reached after retries."""


def _pace() -> None:
    """Block just long enough to respect MIN_INTERVAL_SECONDS since the last request."""
    global _last_request_at
    elapsed = time.monotonic() - _last_request_at
    if elapsed < MIN_INTERVAL_SECONDS:
        time.sleep(MIN_INTERVAL_SECONDS - elapsed)
    _last_request_at = time.monotonic()


def fetch_jobs(limit: int = 20) -> dict:
    """
    Fetch raw job data from Remotive using the shared session client.

    Retries a couple of times with backoff before giving up - this
    covers transient network blips without rotating identities or
    proxies (see DESIGN.md for why that's out of scope for this
    source, and how the same client could be extended if it weren't).
    """
    last_error = None

    for attempt in range(1, MAX_RETRIES + 2):
        _pace()
        try:
            response = _client.get(REMOTIVE_URL, params={"limit": limit})
            response.raise_for_status()
            return response.json()

        except (httpx.HTTPError, ValueError) as exc:
            last_error = exc
            logger.warning("Fetch attempt %d failed: %s", attempt, exc)
            if attempt <= MAX_RETRIES:
                time.sleep(RETRY_BACKOFF_SECONDS * attempt)  # extra backoff on top of pacing

    raise FetchError(f"Could not fetch jobs after {MAX_RETRIES + 1} attempts: {last_error}")
