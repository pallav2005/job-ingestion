# Design Document — Job Listing Ingestion

## Architecture

```mermaid
flowchart LR
    A[Remotive API<br/>public, no auth] -->|httpx.Client session| B[fetcher.py<br/>pacing + retry]
    B --> C[parser.py<br/>validate + normalize]
    C --> D[(SQLite<br/>dedupe by URL)]
    D --> E[FastAPI]
    E --> F[HTML page]
    B -.on repeated failure.-> G[sample_jobs.json<br/>fallback fixture]
    G --> C
```

## 1. Detection surface

What actually gives an automated client away on a hard target like LinkedIn,
Indeed, Naukri, or Wellfound:

- **Headless/browser fingerprints** — missing `navigator.webdriver` spoofing,
  unusual canvas/WebGL rendering signatures, viewport and font lists that
  don't match a real device, TLS/JA3 fingerprints that differ from a real
  browser's handshake.
- **Request timing** — perfectly even intervals between requests, or bursts
  no human clicking through pages could produce. Humans pause, scroll, get
  distracted; bots don't unless told to.
- **Missing/inconsistent headers** — no `Accept-Language`, no `Referer` chain
  between pages, a `User-Agent` that doesn't match the rest of the header
  set, or headers present on the first request and silently absent on the
  tenth.
- **Behavioral patterns** — no mouse movement or scroll events before a click
  (invisible to a plain HTTP client anyway), requesting pages in an order no
  browsing session would follow (e.g. every job's detail page without ever
  hitting a search/listing page first), and — the biggest one — sustained
  request volume from a single IP with no session/cookie continuity.

**What this project's design accounts for:** almost none of the above are
relevant, on purpose. Remotive is a public JSON API with no login and no
anti-bot layer, so there's nothing to fingerprint around. The fetcher still
does the two things that would matter even here — an honest `User-Agent`
(§ Ingestion strategy) and consistent pacing — because those are good
citizenship regardless of whether the source is watching.

## 2. Ingestion strategy

**Session/identity management** — `fetcher.py` opens one `httpx.Client()` and
reuses it for every request (see `_client` module-level singleton), rather
than opening a fresh connection per call. That's a real, consistent identity:
one TLS session, one connection pool, one set of headers. For a harder
target this is the piece that would grow — a logged-in session's cookies
live on the client object, and a pool of clients (each with its own
cookie jar and User-Agent) is the natural way to represent multiple
"identities" without literally spoofing anyone.

**Pacing** — `MIN_INTERVAL_SECONDS` enforces a floor between requests
regardless of how the caller behaves (`_pace()` in `fetcher.py`), plus
exponential-ish backoff on failure (`RETRY_BACKOFF_SECONDS * attempt`).
This is throttling from the client side, which is the boring, ToS-compliant
half of "pacing" — no attempt to guess or evade a server's actual rate
limit.

**Rotation** — deliberately **not implemented**. Rotating IPs/proxies or
User-Agents to look like different real users is exactly the kind of
evasion the assessment's scope guardrail rules out, and it isn't needed
against a source with no rate-limit wall to route around. If this pipeline
targeted a harder source under a ToS that permitted automated access with
rate limits, the extension point is `fetcher.py`'s `_client` — swap the
single client for a small pool, and add proxy config per client. The
architecture doesn't need to change; only that one file would grow.

**Plan B when the primary approach gets shut down** — this is the whole
point of `main.py`'s try/except around `fetch_jobs()`. On `FetchError` it
loads `app/sample_jobs.json` and tags those rows `source="fallback"` so
it's visible in the UI, rather than the app just breaking. During testing,
Remotive actually returned a live `403` from one of my environments — the
fallback engaged automatically, unmodified, exactly as designed. For a real
week-long build I'd add a second real source (a different job-board RSS
feed) as the fallback instead of a static fixture, so "plan B" is still
live data, just from a different door.

## 3. Resilience

- **Empty response** — `parser.parse_jobs()` checks `raw_data.get("jobs",
  [])`; an empty list returns `[]` and logs it, not an exception.
- **Missing fields** — each record is checked against
  `REQUIRED_FIELDS = ("title", "company_name", "url")` with `.get()`, not
  direct key access. A record missing any of them is skipped and logged;
  the rest of the batch still processes.
- **Markup/schema changes overnight** — because parsing uses `.get()`
  throughout instead of `raw["field"]`, a renamed or removed field degrades
  to "that job gets skipped" or "zero jobs parsed," both of which are
  visible in logs and in the `/ingest` response body (`fetched: 0`) — never
  a stack trace that takes the process down.
- **Rate-limited/blocked mid-run** — retries twice with backoff, then raises
  a typed `FetchError` that `main.py` specifically catches (not a bare
  `except:`) and routes to the fallback fixture.
- **Dedupe on re-run** — `database.save_jobs()` uses `INSERT OR IGNORE` on a
  `UNIQUE` URL column, so re-ingesting after a partial failure never
  double-inserts.

## 4. Where I'd stop

I'd stop at anything that requires authenticating as a user I don't
control, anything that defeats a CAPTCHA or bot-detection system, and
anything that disguises the client's identity — rotating proxies or
User-Agents specifically to look like different real people, rather than
just being a well-behaved single client. Scraping a logged-in LinkedIn
session, for instance, is on the wrong side of that line even if it's
technically doable in an afternoon.

Remotive's API needs none of that — which is exactly why I picked it for
the live demo. The line didn't need to be tested here, but the design above
(session-per-client, no rotation, honest headers, client-side pacing) is
built to hold even against a source that would test it.
