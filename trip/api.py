"""Local application. Start with python -m uvicorn trip.api:app --host 127.0.0.1."""

from collections import deque
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .engine import Hosted, Services, ask, plan
from .providers import Provider, server_settings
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


class PlannerRequest(Question):
    ai: bool = False


def create_app(db=DB, corpus=CORPUS, live=False, ai=False, provider=None):
    provider = provider or Provider.from_settings(server_settings())
    attempts = deque()

    def reserve():
        with lock:
            now = monotonic()
            while attempts and attempts[0] <= now - 3600:
                attempts.popleft()
            if len(attempts) >= 10:
                return False
            attempts.append(now)
            return True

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
        return {
            "active": len(sync()),
            "mode": "hosted" if live else "local",
            "ai": ai,
            "provider": provider.name if ai or live else None,
            "configured": bool(provider.key) if ai or live else False,
        }

    @api.post("/ask")
    def query(payload: PlannerRequest):
        try:
            docs = sync()
            fallback = {}
            if payload.ai:
                reason = "AI planning is disabled."
                if ai and not provider.key:
                    reason = f"{provider.name} is missing its API key."
                elif ai and reserve():
                    from .agent import Models, run

                    try:
                        return run(
                            payload.question, payload.island, docs, Models(provider)
                        )
                    except Exception:  # noqa: BLE001 - avoid exposing provider errors
                        reason = (
                            f"{provider.name} could not produce a verified selection."
                        )
                elif ai:
                    reason = "The hourly AI request limit has been reached."
                fallback = {"fallback": reason + " Using the standard planner."}
            request_plan = plan(
                {"question": payload.question, "island": payload.island}
            )
            use_hosted = (
                not payload.ai and live and docs and request_plan["pending"] is not None
            )
            services = Services(docs, Hosted(docs, provider) if use_hosted else None)
            result = ask(payload.question, services, payload.island)
        except Exception:  # noqa: BLE001 - never expose provider details over HTTP
            raise HTTPException(503, "The source service is unavailable.") from None
        if result["error"]:
            raise HTTPException(503, "The source service is unavailable.")
        return {
            **result["answer"],
            **fallback,
            "route": result["route"],
            "rounds": result["rounds"],
            "gaps": result["gaps"],
            "trace": result["trace"],
        }

    return api


def configured_app():
    settings = server_settings()
    return create_app(
        live=settings.get("TRIPLENS_LIVE") == "1",
        ai=settings.get("TRIPLENS_AI") == "1",
        provider=Provider.from_settings(settings),
    )


app = configured_app()
