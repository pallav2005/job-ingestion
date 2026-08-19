# Decisions

**1. Why this ingestion strategy over the obvious alternative I rejected?**

The obvious alternative was scraping a real target's HTML (LinkedIn, Naukri,
Wellfound) with a headless browser and BeautifulSoup. I rejected it because
every one of those either requires a logged-in session or runs straight into
the bot-detection stack the assessment explicitly says not to fight
(fingerprint evasion, CAPTCHA bypass, IP rotation). Remotive's public JSON
API gives the same architectural problem — session handling, pacing, retry,
fallback, normalize, store, serve — without needing to evade anything, so
the demo proves the pipeline design rather than my ability to dodge
detection. Full detection-surface and rotation reasoning is in `DESIGN.md`.

**2. One trade-off I made under the time limit, and what I'd do with a real
week**

I skipped building a generic multi-source abstraction (an interface a second
scraper could implement) and skipped real proxy/identity rotation — both
would be speculative complexity against a single source that doesn't need
them. With a week, I'd add a second live source as the fallback (a different
job-board RSS feed, not a static fixture) so "plan B" is still real data,
add a small connection-pool version of the `httpx.Client` in `fetcher.py` so
multiple identities are a config change rather than a rewrite, and add a
scheduler instead of the manual `/ingest` trigger.

**3. Where I used AI tools, and what I personally verified or changed
afterward**

I used Claude to scaffold the project structure and write first drafts of
`fetcher.py`, `parser.py`, `database.py`, and the tests. I ran the app
end-to-end myself (`uvicorn app.main:app`, hit `/ingest`, loaded `/`) rather
than trusting it would just work — it didn't on the first pass:
`main.py` called `TemplateResponse` with the old Starlette argument order,
which raised `TypeError: unhashable type: 'dict'` on the installed version.
I fixed it to the current signature. I also read `parser.py` line-by-line
and kept the per-record validation as skip-and-log rather than raise —
a conscious choice so one malformed job can't take down a whole ingestion
run, not something I took as given.
