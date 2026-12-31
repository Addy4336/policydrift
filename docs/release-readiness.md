# Production readiness review

**Suitable for a portfolio demonstration.** Treat generated answers as a way to inspect archived evidence. The service has no uptime guarantee or continuous policy feed. [Walkthrough](policydrift-demo.webm) · [Policy replay](policy-updates.md) · [Technical overview](portfolio_brief.md).

## Product check on 1 January 2027 IST

The public home page, API health, scheme list and aggregate report endpoint returned HTTP 200. At 390 px width in headless Chrome the historical Gujarati comparison showed ₹20,000 and the live English second-loan question produced an answer and request ID. The archive contains 440 passages from 66 hash-checked releases.

We ran the [15 development probes](../scripts/demo_eval.py) against the public API and the candidate FastAPI app with lexical retrieval and live Groq calls. The candidate used a local TestClient. Each case was saved separately after a file lock interrupted the public log. We kept the first five responses, including the pending checkpoint. One candidate F1 request returned 503 and succeeded on retry. The figures below count one completed response per question.

| Probe outcome | Public API before patch | Local candidate |
|---|---:|---:|
| Expected value present and at least one citation marker | 9/9 | 9/9 |
| Out-of-scope declines without sources | 6/6 | 6/6 |
| Declines containing the requested script | 4/6 | 6/6 |
| Passed stricter checks including numeric support and qualifier flags | 9/15 | 11/15 |

The stricter checks are applied to both sets of saved responses. They check for the requested script, not fluency. They allow visible provisional-date warnings. They cannot establish legal correctness or a causal improvement. The public API defaulted to the UTC date during this run, while the candidate defaults to the Indian date. Explicit historical dates take precedence.

- Public review cases were A2, A5 and F1 for figures, A7 for the holding-period boundary and O2/O6 for English replies to Hindi questions.
- Candidate review cases were A2 (citation in the next sentence), A3 (a digit in the answer versus a number word in the source), A8 (an inclusive boundary) and F1 (a repeated unsupported premise and an eligibility flag). A warning requires inspection and can be a false positive.
- The candidate uses fixed localized refusals. It also withholds the disputed numeric ₹5 lakh figure for KCC v2 when detected by the parser. This narrow safeguard does not resolve the [source dispute](kcc-adjudication.md) or cover every paraphrase.

To repeat against a running API, use the following command from the repo root. It consumes provider quota and exits nonzero for flagged cases. Preserve the JSON and inspect the failures field before retrying.

~~~sh
uv run --no-sync python scripts/demo_eval.py --api http://127.0.0.1:8000 --out demo-check.json
~~~

## Earlier release checks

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

## Operational checklist for future releases

1. Confirm credential rotation for any keys previously shared and check free-tier limits. Review the [deployment instructions](deploy.md) and production CORS origins.
2. Obtain independent Hindi and Gujarati review and resolve or retain visible caveats for provisional dates. Verify the [qualifier worksheet](qualifier_review.md). Do not tune on held-out answers.
3. Check a release preview against the candidate API with dev questions in each language. Verify citations against releases, check a date boundary, and check refusal on unsupported material. Verify the published aggregate test report and the request ID on errors. The local walkthrough serves archived data.
4. Review the complete draft PR and both CI jobs before merging. If a deployment fails, restore the prior web and API deployments together.
