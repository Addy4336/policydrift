# Diagnosing demo requests

Copy the request ID from the answer details or error message and search API stdout for that ID. For local development, start the API with `uv run uvicorn api.main:app`. Each handled application request produces a JSON line with event name `demo.request`. The browser Network panel exposes the same ID in `X-Request-ID` and the stage durations in `Server-Timing`. Network failures before the API receives a request have no server ID.

Read the HTTP status and elapsed time first. Stage durations are milliseconds spent translating, retrieving, generating and checking evidence. Stages appear when executed. Translation and generation include the client cache lookup, limiter waits and internal retries. Each model selection records the configured model, provider, elapsed time, outcome, cache hit on success and whether it was a fallback. A failed primary followed by a successful fallback is visible even when the overall HTTP status is 200. The attempt count describes model selections. Provider HTTP retries occur inside those selections.

Logs contain the registered route template, answer language and decline outcome. The app creates the ID itself. Questions, answers, retrieved text, query strings, authorization headers, API keys and provider error bodies are excluded from these events. Hosting-platform access logs have separate settings.

## Reproduce the latency summary

Save application stdout as UTF-8 JSON lines. Run `python scripts/trace_report.py < requests.jsonl` in a shell supporting input redirection, or `Get-Content requests.jsonl | python scripts/trace_report.py` in PowerShell. The report counts HTTP statuses, failed model selections and requests using fallback. It gives sample size, median and nearest-rank p95 for successful fully cached, mixed, uncached and no-completion requests, plus a separate failure group. A cache miss measures a model-call path. Hosting cold-start time before the app receives a request requires platform measurements.

## Pull-request checks

The PR checks workflow runs on pull requests to main, including updates to draft PRs. It has read-only repository access and uses standard GitHub-hosted runners. Backend checks install the locked Windows environment to avoid the Linux CUDA dependencies, then run lint, format, typing, tests and source verification. Frontend checks use the npm lockfile, lint, build for production, then exercise Chromium. Model responses for browser and API tests are local fixtures. These jobs require no provider secrets, hosted tracing account or paid API calls. The scheduled research workflow is separate.
