# Job Ingestion Demo

A small system that fetches remote job listings from a public API, normalizes
them, stores them in SQLite, and shows them in a minimal web page.

## Architecture

```
Remotive API -> fetcher.py -> parser.py (parse + validate) -> database.py (SQLite)
                                                                     |
                                                              main.py (FastAPI)
                                                                     |
                                                          templates/index.html
```

If the live API is unreachable, `main.py` falls back to a bundled
`app/sample_jobs.json` fixture so the demo still works.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

## Trigger ingestion

Click "Run ingestion" on the page, or:

```bash
curl -X POST http://127.0.0.1:8000/ingest
```

## View jobs

Just load http://127.0.0.1:8000 — it reads straight from SQLite.

## Run tests

```bash
pytest
```

## Deploying (Render, free tier)

1. Push this repo to GitHub.
2. On [render.com](https://render.com) → New → Web Service → connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Deploy. Render's free tier gives an ephemeral filesystem, so `jobs.db`
   resets on redeploy/restart — fine for a demo; call `/ingest` again after
   a cold start to repopulate it.

(Railway works the same way: same build/start commands, no config file
needed for a project this small.)

## Deploying (Vercel)

Vercel detects `app/main.py` as a FastAPI entry point, so no Vercel config is
needed. From the project root:

```bash
npx vercel --prod
```

On Vercel, the SQLite database is written to the function's temporary storage.
It may be cleared when the function is replaced or cold-started, so trigger `POST /ingest` after deployment to populate the current instance.
## Limitations

- Single source (Remotive), first page only — no pagination.
- No scheduler; ingestion is triggered manually.
- No auth on the endpoints (out of scope for this demo).
- Fallback fixture is static sample data, not live.
- SQLite on most free hosts is ephemeral — fine for a demo, not for
  production persistence.

## Docs

- `DESIGN.md` — detection surface, ingestion strategy, resilience, and the
  ToS line, as required by the assessment brief.
- `DECISIONS.md` — the three decision questions from the brief, one page.
