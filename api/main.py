"""FastAPI layer over ``policydrift.demo``. It adds no research logic of its own.

Run from the repository root:

    uv run uvicorn api.main:app --reload --port 8000
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import date
from functools import lru_cache
from pathlib import Path
from time import perf_counter
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from policydrift.demo import DemoService, DemoSettings
from policydrift.demo.tracing import RequestTrace, active_trace
from policydrift.llm import LLMError

ROOT = Path(os.environ.get("POLICYDRIFT_ROOT", Path(__file__).resolve().parents[1]))
ORIGINS = os.environ.get("POLICYDRIFT_CORS", "http://localhost:3000,http://127.0.0.1:3000")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Load the embedding model and vectors once at startup, not on the first question."""
    if os.environ.get("POLICYDRIFT_WARMUP", "1") == "1":
        service().retriever.search("warm-up", 1)
    yield


app = FastAPI(
    lifespan=lifespan,
    title="PolicyDrift API",
    version="0.1.0",
    description=(
        "Version-aware answers about Indian government rules in English, Hindi and Gujarati, "
        "with validated citations and rule-change flags."
    ),
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI's default validation details include rejected values, sometimes the entire body.
    return JSONResponse(
        {"detail": "Check the question (3 to 500 characters), language (en, hi, gu) and date."},
        status_code=422,
    )


@app.middleware("http")
async def trace_request(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    trace = RequestTrace()
    token = active_trace.set(trace)
    error_type = None
    try:
        try:
            response = await call_next(request)
        except Exception as exc:
            error_type = type(exc).__name__
            response = JSONResponse({"detail": "Internal server error"}, status_code=500)
        total_ms = round((perf_counter() - trace.started) * 1000, 2)
        response.headers["X-Request-ID"] = trace.request_id
        timings = {**trace.stages_ms, "total": total_ms}
        response.headers["Server-Timing"] = ", ".join(f"{k};dur={v}" for k, v in timings.items())
        print(
            json.dumps(
                {
                    "event": "demo.request",
                    "request_id": trace.request_id,
                    "route": getattr(request.scope.get("route"), "path", "unmatched"),
                    "status": response.status_code,
                    "elapsed_ms": total_ms,
                    "stages_ms": trace.stages_ms,
                    "attempts": trace.attempts,
                    "language": trace.language,
                    "declined": trace.declined,
                    "error_type": error_type,
                },
                separators=(",", ":"),
            ),
            flush=True,
        )
        return response
    finally:
        active_trace.reset(token)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ORIGINS.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "Server-Timing"],
)


@lru_cache(maxsize=1)
def service() -> DemoService:
    cache = os.environ.get("POLICYDRIFT_CACHE_DIR")
    settings = DemoSettings(
        model_key=os.environ.get("POLICYDRIFT_DEMO_MODEL", DemoSettings.model_key),
        retriever=os.environ.get(
            "POLICYDRIFT_RETRIEVER",
            "lexical" if os.environ.get("VERCEL") == "1" else DemoSettings.retriever,
        ),
        cache_dir=Path(cache) if cache else None,
    )
    return DemoService(ROOT, settings)


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
    language: Literal["en", "hi", "gu"] = "en"
    as_of: date | None = None


@app.get("/api/health")
def health() -> dict[str, object]:
    svc = service()
    return {"status": "ok", "chunks": len(svc.chunks), "model": svc.model_id}


@app.post("/api/ask")
def ask(body: AskRequest) -> dict[str, object]:
    if body.as_of is not None and not date(2015, 1, 1) <= body.as_of <= date(2100, 1, 1):
        raise HTTPException(status_code=422, detail="as_of is out of range")
    try:
        trace = active_trace.get()
        if trace:
            trace.language = body.language
        result = service().ask(body.question, body.language, body.as_of)
        if trace:
            trace.declined = result["declined"]
            result["request_id"] = trace.request_id
        return result
    except LLMError as exc:
        raise HTTPException(
            status_code=503,
            detail="The answer service is temporarily unavailable. Please try again later.",
        ) from exc


@app.get("/api/schemes")
def schemes() -> list[dict[str, object]]:
    return service().schemes()


@app.get("/api/examples")
def examples() -> dict[str, list[str]]:
    return service().examples()


@app.get("/api/results")
def results() -> dict[str, str | None]:
    def read(split: str) -> str | None:
        path = ROOT / "paper" / split / "results.md"
        return path.read_text(encoding="utf-8") if path.exists() else None

    return {"dev": read("dev") or "", "test": read("test")}
