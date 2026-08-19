"""
FastAPI app: two routes.

  GET  /          -> render current jobs from the database
  POST /ingest     -> run the pipeline (fetch -> parse -> save)

Kept to two endpoints on purpose - this is Part 1, demonstrating the
ingestion architecture, not a full job board product.
"""

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import database
from app.fetcher import fetch_jobs, FetchError
from app.parser import parse_jobs

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()  # create the jobs table if it doesn't exist yet
    yield


app = FastAPI(title="Job Ingestion Demo", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent.parent / "static")), name="static")
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))

FALLBACK_FILE = Path(__file__).parent / "sample_jobs.json"


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    jobs = database.get_all_jobs()
    return templates.TemplateResponse(request, "index.html", {"jobs": jobs})


@app.post("/ingest")
def ingest():
    """
    Run the ingestion pipeline once. Falls back to a local fixture
    if the live source can't be reached, so the demo never just
    breaks (requirement #3: resilience / clear fallback).
    """
    try:
        raw_data = fetch_jobs()
        used_fallback = False
    except FetchError as exc:
        logger.error("Live fetch failed, using fallback source: %s", exc)
        raw_data = json.loads(FALLBACK_FILE.read_text())
        used_fallback = True

    jobs = parse_jobs(raw_data)
    if used_fallback:
        for job in jobs:
            job.source = "fallback"

    new_count = database.save_jobs(jobs)

    return {
        "fetched": len(jobs),
        "new": new_count,
        "used_fallback": used_fallback,
    }
