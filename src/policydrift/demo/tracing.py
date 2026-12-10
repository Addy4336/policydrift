"""Request-local demo telemetry. Only allowlisted operational fields enter the event."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from time import perf_counter
from uuid import uuid4

from policydrift.llm import LLMClient, LLMRequest, LLMResponse


@dataclass
class RequestTrace:
    request_id: str = field(default_factory=lambda: uuid4().hex)
    started: float = field(default_factory=perf_counter)
    stages_ms: dict[str, float] = field(default_factory=dict)
    attempts: list[dict[str, object]] = field(default_factory=list)
    language: str | None = None
    declined: bool | None = None


active_trace: ContextVar[RequestTrace | None] = ContextVar("demo_trace", default=None)


@contextmanager
def stage(name: str) -> Iterator[None]:
    trace = active_trace.get()
    if trace is None:
        yield
        return
    start = perf_counter()
    try:
        yield
    finally:
        elapsed = (perf_counter() - start) * 1000
        trace.stages_ms[name] = round(trace.stages_ms.get(name, 0) + elapsed, 2)


def traced_completion(client: LLMClient, request: LLMRequest, *, fallback: bool) -> LLMResponse:
    trace = active_trace.get()
    if trace is None:
        return client.complete(request)
    name = "translation" if request.purpose == "demo-translate" else "generation"
    attempt: dict[str, object] = {
        "stage": name,
        "provider": request.provider,
        "model": request.model,
        "fallback": fallback,
        "outcome": "error",
        "cached": None,
    }
    start = perf_counter()
    try:
        with stage(name):
            response = client.complete(request)
        attempt.update(outcome="ok", cached=response.cached)
        return response
    finally:
        attempt["elapsed_ms"] = round((perf_counter() - start) * 1000, 2)
        trace.attempts.append(attempt)
