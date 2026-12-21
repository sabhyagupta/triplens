"""Local application. Start with python -m uvicorn trip.api:app --host 127.0.0.1."""

import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .engine import Hosted, Services, ask, plan
from .storage import CORPUS, DB, refresh, snapshot


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=800)
    island: Literal["hawaii_island", "maui", "oahu"] | None = None

    @field_validator("island", mode="before")
    @classmethod
    def all_islands(cls, value):
        # Older browser tabs send the empty select value for All islands.
        return None if value == "" else value


def create_app(db=DB, corpus=CORPUS, live=False):
    lock = Lock()
    last = None

    def sync():
        nonlocal last
        with lock:
            stat = corpus.stat()
            today = datetime.now(UTC).date()
            marker = (today, stat.st_mtime_ns, stat.st_size)
            if marker != last:
                refresh(db, corpus, today)
                last = marker
            return snapshot(db, today)

    @asynccontextmanager
    async def lifespan(app):
        sync()
        yield

    api = FastAPI(title="TripLens", lifespan=lifespan)

    @api.get("/")
    def home():
        return FileResponse(Path(__file__).with_name("index.html"))

    @api.get("/health")
    def health():
        return {"active": len(sync()), "mode": "hosted" if live else "local"}

    @api.post("/ask")
    def query(payload: Question):
        try:
            docs = sync()
            request_plan = plan(
                {"question": payload.question, "island": payload.island}
            )
            use_hosted = live and docs and request_plan["pending"] is not None
            services = Services(docs, Hosted(docs) if use_hosted else None)
            result = ask(payload.question, services, payload.island)
        except Exception:  # noqa: BLE001 - never expose provider details over HTTP
            raise HTTPException(503, "The source service is unavailable.") from None
        if result["error"]:
            raise HTTPException(503, "The source service is unavailable.")
        return {
            **result["answer"],
            "route": result["route"],
            "rounds": result["rounds"],
            "gaps": result["gaps"],
            "trace": result["trace"],
        }

    return api


app = create_app(live=os.getenv("TRIPLENS_LIVE") == "1")
