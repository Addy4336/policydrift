"""Summarize PolicyDrift API stdout. Pipe JSON lines into python scripts/trace_report.py."""

from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable
from statistics import median
from typing import Any


def summarize(lines: Iterable[str]) -> dict[str, Any]:
    timings: dict[str, list[float]] = defaultdict(list)
    statuses: Counter[str] = Counter()
    failed_stages: Counter[str] = Counter()
    fallback_requests = 0
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("event") != "demo.request":
            continue
        if event["route"] != "/api/ask":
            continue
        status = event["status"]
        statuses[str(status)] += 1
        attempts = event["attempts"]
        fallback_requests += any(a["fallback"] for a in attempts)
        for attempt in attempts:
            if attempt["outcome"] == "error":
                failed_stages[attempt["stage"]] += 1
        if status >= 400:
            group = "failed"
        elif not attempts:
            group = "no_completion"
        elif all(a["cached"] is True for a in attempts):
            group = "all_cached"
        elif any(a["cached"] is True for a in attempts):
            group = "mixed"
        else:
            group = "uncached"
        timings[group].append(event["elapsed_ms"])
    return {
        "requests": sum(statuses.values()),
        "statuses": dict(statuses),
        "requests_using_fallback": fallback_requests,
        "failed_model_attempts": dict(failed_stages),
        "latency_ms": {
            key: {
                "n": len(values),
                "p50": median(values),
                "p95": sorted(values)[math.ceil(len(values) * 0.95) - 1],
            }
            for key, values in sorted(timings.items())
        },
    }


if __name__ == "__main__":
    print(json.dumps(summarize(sys.stdin), indent=2))
