# PolicyDrift

**Ask about an Indian government scheme in English, Hindi or Gujarati.** Choose a date, see the rule version used and open the official source behind each citation.

[Try the live assistant](https://policydrift-lime.vercel.app) · [Compare two loan limits](https://policydrift-lime.vercel.app/compare/pm-svanidhi?lang=en&date=2024-01-01) · [Watch the walkthrough](docs/policydrift-demo.webm) · [API health](https://policydrift-api.vercel.app/api/health)

## Try it in a minute

1. Ask “What is the maximum second loan under PM SVANidhi?” with the date set to 1 January 2024.
2. Change the date to 1 November 2026. The archive shows ₹20,000 and ₹25,000 respectively. Open a citation to check the wording and look for the provisional date warning.
3. Try asking about deepfake watermarking rules. The archive does not cover that topic. The assistant should decline.

The comparison page uses reviewed examples and works without a model call. The live assistant uses a free-tier provider with variable availability. Use public examples and leave out personal information.

![PolicyDrift answer showing a rule change, a citation and evidence checks](docs/img/demo-answer.jpg)

## Engineering highlights

- **Version-aware retrieval.** The archive contains 440 passages from 66 [official releases](data/SOURCES.md) across 14 registered schemes and rule groups. Each capture has a source URL and SHA-256 hash. Date filters restrict the answer context. A separate search shows other versions.
- **Multilingual questions.** The hosted API translates Hindi and Gujarati queries for English BM25 retrieval. It routes each question to one scheme. The research pipeline evaluates dense retrieval separately.
- **Evidence checks.** The API checks citation IDs and looks for numeric claims in passages cited in the same sentence. It handles Indian number grouping and native digits. Additional checks flag selected eligibility and threshold issues. A matching number alone cannot establish that a claim is true.
- **Operational controls.** [Request IDs and stage timings](docs/request_tracing.md) support troubleshooting. The demo uses a bounded in-memory cache, retries and model fallback. Workers can share a provider quota.
- **Release checks.** [CI](.github/workflows/pr-checks.yml) runs Python checks, a frontend build and Playwright tests. The [release review](docs/release-readiness.md) distinguishes live checks from offline fixtures.

This is a portfolio demo over a curated snapshot. It cannot guarantee the latest law or personal eligibility. Check the primary source before relying on a result.

## Architecture

```mermaid
flowchart LR
  subgraph Data
    A[Official releases<br/>PIB, ministries] --> B[Ingest: capture, hash,<br/>chunk, attach version dates]
    B --> C[(440 versioned passages)]
    R[schemes.yaml<br/>version registry] --> B
  end
  subgraph Research
    C --> D[E5 exact search<br/>YAML experiments]
    D --> L[Cached, rate-limited<br/>LLM client]
    D --> S[Scoring: number matcher<br/>+ LLM judge]
    S --> P[Analysis: McNemar, Holm,<br/>fact-cluster bootstrap<br/>tables and figures]
  end
  subgraph Demo
    Q[Question en/hi/gu<br/>+ as-of date] --> T[Translate, route<br/>to scheme]
    T --> F[BM25 retrieval<br/>filtered by date]
    C --> F
    F --> L
    L --> V[Validate citations<br/>and figures]
    V --> W[FastAPI → Next.js]
  end
```

The research pipeline and the demo share one Python package, `src/policydrift`. The API in `api/` is a thin layer over it.

| Area | Choices |
|---|---|
| Language models | Gemini and Groq free tiers behind one client: per-provider rate limits, SQLite caching and retries for research, bounded memory caching and model fallback for the demo |
| Retrieval | `intfloat/multilingual-e5-base`, exact cosine search with scheme, version, language and date filters; pgvector schema for Supabase |
| Backend | Python 3.12, uv, pydantic, Typer CLI, FastAPI |
| Front end | Next.js 16, TypeScript (strict), Tailwind CSS; Noto Sans Devanagari and Gujarati |
| Quality | pytest, Playwright, mypy strict, ruff; every experiment is one YAML config and one command |

## Run it

You need Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 20 or newer, and free API keys for Groq (the demo) and Gemini (the experiments) in `.env` (see `.env.example`).

```bash
uv sync --frozen
# Match the hosted retriever without downloading model weights.
# On PowerShell use $env:POLICYDRIFT_RETRIEVER = "lexical"
export POLICYDRIFT_RETRIEVER=lexical
uv run uvicorn api.main:app --port 8000
```

```bash
cd web && npm ci && npm run dev
```

Open http://localhost:3000. To run the front end without the backend, set `NEXT_PUBLIC_DEMO_FIXTURES=1`.

## Evaluation and research

[Held-out results](paper/test/results.md) · [Evidence checks](paper/evidence_checks.md) · [Publication audit](docs/publication-audit.md) · [Measurement draft](paper/measurement-paper.md)

The experiments measure how retrieval and prompting affect outdated answers. They do not establish that errors come from memorisation. The [source review](docs/kcc-adjudication.md) explains disputed KCC targets. Independent passage judgments remain pending.

Pre-registered hypotheses ([docs/preregistration.md](docs/preregistration.md), frozen at git tag `prereg-freeze` before any test-split run):

- **H1:** RAG agents give outdated answers even when the current rule is retrieved.
- **H2:** this happens more in Hindi and Gujarati than in English.
- **H3:** mitigations reduce it, at different cost and latency.

**Benchmark (PolicyDrift-Bench).** 42 benchmark facts from 13 of the 14 registered schemes (income tax, GST, MSP, PM Mudra, PM SVANidhi, PM Ujjwala, PMAY-Urban, KCC and others). 85 items reviewed by one person, each asked in en, hi and gu (255 questions). The split is by scheme, and the test split is frozen and checksummed. The loader refuses to return it without an explicit `--final` flag.

**Conditions.** R0 no retrieval; R1 standard top-k RAG over all versions; R2 current version only; R3 both versions with effective dates; R4 both versions without dates. **Mitigations:** M-a1 date-stamped prompt, M-a2 validity statement, M-b conflict-checker agent, M-c version-filtered retrieval.

### Development-split findings (not confirmatory)

28 items, 14 facts, 3 models (gemini-3.1-flash-lite, gemini-3.5-flash-lite, gpt-oss-20b). Full tables are in [paper/dev/results.md](paper/dev/results.md) and the narrative in [docs/phase4_dev_results.md](docs/phase4_dev_results.md).

| Finding | Dev evidence |
|---|---|
| Closed-book responses | Closed-book (R0): 48–67% of answers give the outdated value |
| Current version only | R2: 0.0% outdated |
| With both versions retrieved, stale answers return | R3: 24.2% overall; 10.0% (95% CI 1.1–20.4%) when the current value is in the context |
| In plain RAG, staleness is mostly a retrieval failure | R1: in 38 of 40 stale answers the current-version passage was never retrieved |
| Date-stamped prompt | R3, current value in context, two Gemini models: M-a1 6.7% → 0.0% (9 fixed, 0 broken), at no extra cost |
| Conflict checker | Same setting: M-b 6.7% → 0.0%, 2.1 calls and 2.2× tokens per answer; M-a2 (validity statement) does not help |
| Version filtering removes stale answers, but costs refusals and needs correct dates | R1: M-c 17.9% → 0.0%, with 13% refusals; with inverted dates, refusals nearly double |
| Language comparison on dev | hi vs en: no difference; gu slightly better than en |

Intervals are bootstrapped over facts, since answers about the same fact are not independent. With 14 dev facts they are wide. See the [separate held-out report](paper/test/results.md) and [audit](docs/research-evidence.md).

**Scorer validation.** A deterministic number matcher scores answers first and an LLM judge (gpt-oss-120b) handles the rest. The [audit](docs/publication-audit.md) distinguishes automated labels from independent validation. Treat these estimates as exploratory.

## Reproduce the research

```bash
uv run policydrift ingest verify                                   # every source against its SHA-256
uv run policydrift run configs/experiments/dev-baseline.yaml       # one experiment, one command
uv run policydrift score runs/<run_id>                             # matcher, then the LLM judge
uv run policydrift paper --manifest paper/runs.dev.yaml            # all tables and figures
uv run pytest && uv run mypy src && uv run ruff check .
```

The final test run is `uv run --no-sync python scripts/finish_final.py` (see [docs/final_run.md](docs/final_run.md)). Uncached calls consume quota. Use the report-only commands in the [audit](docs/research-evidence.md) for existing scored runs.

## Limitations

- Two of the three models share one provider and training lineage, and gpt-oss-20b was dropped from the final run because the free tier was too slow. This is logged in the deviation table.
- The benchmark has a single reviewer. Independent judge validation is pending.
- Three dev facts are hard to retrieve: the passage with the current value is often not in the top-k. The demo routes to one scheme and shows 8 passages, which fixes the cases tested but is not a general guarantee.
- The Hindi and Gujarati interface text and answers need a native speaker's review.
- This is a research prototype. It is not legal or financial advice.

## Repository map

```
data/            sources, version registry, curated facts, benchmark (test split frozen)
src/policydrift/ ingest, retrieval, llm, bench, experiments, agents, scoring, analysis, citations, demo
api/             FastAPI app
web/             Next.js app
configs/         models, dev experiments, final (test) experiments
paper/           generated tables and figures (development and held-out)
docs/            pre-registration, related work, retrieval notes, dev results
```
