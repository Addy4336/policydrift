# Production readiness review

**Decision — keep the release candidate in draft.** Local tests cover rendering, navigation, answer validation and provider failure paths. Production still runs the earlier release. See the [recorded walkthrough](policydrift-demo.webm), [policy replay](policy-updates.md) and [research audit](research-evidence.md).

## What was verified

- The old mobile layout clipped the submit button on a 360 × 800 screen. The regression test now checks full visibility in all three languages, dark mode and reduced motion. The examples and the reviewed comparison remain available below the primary task.
- Keyboard tests cover language selection, invalid dates, minimum length, duplicate submission, cancellation and retry. The browser cancels its request. A model call already in progress may still use quota.
- Bad JSON, malformed reports, HTTP 422, 429 and 503 responses and offline failures are exercised without a model key. The API rejects invalid bodies without reflecting the submitted text. Request IDs are retained for troubleshooting.
- The demo reuses up to 256 completions per process in memory. Cold starts, separate workers and eviction can lead to new calls. Existing local SQLite files were left untouched. Research retains its disk cache. The underlying provider still receives submitted content. Avoid personal data.
- A simulated provider limit switched to the configured fallback. Both models can share a provider quota. Client deadlines and per-process rate limiting do not enforce a global budget.
- Read-only checks of the existing deployment returned HTTP 200 for the site, health and results. Health reported 440 chunks. The old deployment had no test report. These read-only checks preceded the [live provider evaluation](live-release.md).

## Reproduce locally

Run from the root after syncing the lockfiles. Playwright requires an installed browser. CI uses Chromium and local Windows verification used Edge.

```powershell
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy src api/main.py
uv run --no-sync pytest
uv run --no-sync policydrift ingest verify
Set-Location web
npm.cmd run lint
npm.cmd run build
$env:PW_PRODUCTION = "1"
$env:PW_CHANNEL = "msedge"
npm.cmd run test:e2e
```

## Before merging

1. Confirm credential rotation for any keys previously shared and check free-tier limits. Review the [deployment instructions](deploy.md) and production CORS origins.
2. Obtain independent Hindi and Gujarati review and resolve or retain visible caveats for provisional dates. Verify the [qualifier worksheet](qualifier_review.md). Do not tune on held-out answers.
3. Check a release preview against the candidate API with dev questions in each language. Verify citations against releases, check a date boundary, and check refusal on unsupported material. Verify the published aggregate test report and the request ID on errors. The local walkthrough serves archived data.
4. Review the complete draft PR and both CI jobs before merging. If a deployment fails, restore the prior web and API deployments together.
