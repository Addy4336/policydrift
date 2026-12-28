# PolicyDrift research evidence

**Update** — [Publication audit and validation protocol](publication-audit.md) and [exploratory sensitivity tables](../paper/audit.md) supersede the earlier reconstruction limits below. The numeric flag does not establish that a passage supports the fact.

**The draft branch includes the [held-out report](../paper/test/results.md) and a separate development audit.** This audit checked [feature/policy-evidence at 8556116](https://github.com/Addy4336/policydrift/tree/8556116a1de2c505cfde632ea05313094defcce7) and GitHub metadata through 2026-12-27 UTC.

## Final run status

- GitHub listed 23 `final-results-*` [branches](https://github.com/Addy4336/policydrift/branches/all), from run [47547016221](https://github.com/Addy4336/policydrift/actions/runs/47547016221) on December 5 through [52130060320](https://github.com/Addy4336/policydrift/actions/runs/52130060320) on December 27. The [daily workflow](https://github.com/Addy4336/policydrift/actions/workflows/final-run.yml) remained active. It restores cached state, so these branches do not establish independent replications.
- A green run alone is ambiguous. The [workflow](../.github/workflows/final-run.yml) accepts exit 3 for incomplete work and 0 for a completed build. The latest run succeeded **including** the publication step gated on 0. Branch `final-results-52130060320` pointed to `43b8e3d`, a direct child of the run's source and observed main tip `1589639`. The step pushes before attempting PR creation and tolerates a failed PR command. The [all-state PR list](https://github.com/Addy4336/policydrift/pulls?q=is%3Apr) showed only [draft #1](https://github.com/Addy4336/policydrift/pull/1) for the feature branch. The reason for the absent results PR is unknown.
- The [driver](../scripts/finish_final.py) checks ten configurations across two Gemini models. After three attempts it accepts up to 5% missing answers per configuration. Completion establishes neither full coverage nor any hypothesis outcome. See the [preregistration and deviations](preregistration.md), [freeze tag](https://github.com/Addy4336/policydrift/tree/prereg-freeze) and [run guide](final_run.md).

## Held-out report

The report, figures, exported outcomes and [run manifest](../paper/runs.test.yaml) come from [43b8e3d](https://github.com/Addy4336/policydrift/commit/43b8e3d). The initial workflow audit used metadata only. The subsequent publication check compared all 2,688 exported slots against the manifest and [outcome counts](../paper/test/tables/label_distribution.md). The missing column includes one unresolved checker label. No test questions were used to adjust the system.

- [H1](../paper/test/tables/h1.md) restricted to passages containing the current value gave 6.8% stale at R3 (190 answers, 95% interval 1.9% to 13.3%) and 1.1% at R2 (282 answers). Neither lower bound cleared 2%.
- [H2](../paper/test/tables/h2.md) used the paired fallback. Neither language contrast established a higher rate than English. This does not demonstrate equivalence.
- [H3](../paper/test/tables/h3_r3.md) shows 6.9% to 1.6% stale for the checker across 189 matched pairs. Current answers rose from 75.7% to 78.8%, refusals from 13.8% to 15.9%, and tokens to 2.2 times baseline. The date prompt also improved staleness at 190 pairs. Compare [all pairs](../paper/test/tables/h3_r3_all_answers.md) before generalizing. Both answerers share a model family. Repeated questions about a fact are dependent.

Run `uv run pytest tests/test_published_results.py` to verify counts, rates, unique slots and report inclusion from a clone. With the original scored directories available, regenerate with `uv run --no-sync policydrift paper --manifest paper/runs.test.yaml --final --out analysis_tmp/test-evidence`. The public CSV lacks retrieval flags, so the restricted estimates cannot be independently reconstructed from that export alone. This audit did not rerun inference or refit the analysis.

## What the benchmark measures

Can a model answer a policy question with the applicable value when old and current rules coexist? The [retriever](retrieval.md) ranks versioned English passages locally by cosine similarity using multilingual E5 embeddings. Dev covers 14 facts, two question styles per fact and three question languages (English, Hindi, Gujarati), giving 84 planned slots per model and condition.

1. [Experiments](../src/policydrift/experiments/) compare closed-book R0, unrestricted top-k R1, current-only R2 and retrieval from both versions with dates shown (R3) or hidden (R4). Retrieving a current document can still miss the sentence containing the value.
2. [Mitigations](../src/policydrift/agents/) add today's date and an instruction (M-a1), state passage validity periods (M-a2), check a draft and retry on conflict (M-b), or filter retrieval by effective date (M-c).
3. [Scoring](../src/policydrift/scoring/) matches answers to known values and routes ambiguous cases to a judge. [Analysis](../src/policydrift/analysis/) separates current, outdated, refusal and other labels, excludes missing or unresolved answers from answered rates, and pairs by model, item and language. A reduction in stale answers can include abstentions.

## Dev provenance

The [manifest](../paper/runs.dev.yaml) and [report](../paper/dev/results.md) were last updated together in [798f9ee](https://github.com/Addy4336/policydrift/commit/798f9eeff510eb862f1a19aa9e139e9421a64102). Use these for denominators. The [Phase 4 draft](phase4_dev_results.md) also preserves earlier partial counts, including 247 baseline R1 pairs before gap filling.

- I loaded all 23 local dev directories with the [repository loader](../src/policydrift/analysis/data.py). It checks answer and score alignment and replaces an entire mitigation × condition × model group when a later run supplies it. All 2,647 rows matched the [committed CSV](../paper/dev/tables/answers.csv) in order across all ten columns, including 11 missing labels. These rows span conditions and arms with uneven coverage. See the [label counts](../paper/dev/tables/label_distribution.md).
- Of 22 local run records, 13 reported clean checkouts and nine reported dirty ones (`2411788` × 1, `b009a6b` × 7, `c05927e` × 1). For `dev-baseline-oss20b-20261103T121736Z`, the loader used the [dev configuration](../configs/experiments/dev-baseline-oss20b.yaml) because run.json was absent. Commit IDs alone cannot reconstruct those working trees. The comparison verifies exported rows, not original generation or human label accuracy.

## Where dev answers went wrong

Across Gemini 3.1 Flash-Lite, Gemini 3.5 Flash-Lite and GPT-OSS-20B, [all R3 answers](../paper/dev/tables/h1_all_answers.md) included 61/252 outdated answers (24.2%). Splitting the scored baseline by the recorded current-value flag explains the difference from the [restricted estimate](../paper/dev/tables/h1.md).

| R3 context | Outdated | Concentration of errors |
|---|---:|---|
| Current value absent | 41/51 (80.4%) | SVANidhi first and second loans (18 and 15), PMUY refills (8) |
| Current value present | 20/201 (10.0%) | PMAY income ceiling and tenure (9 and 5), PMUY subsidy (5), capital gains rate (1) |

The first group shows a retrieval gap. The second shows stale answers despite available evidence. The flag alone cannot identify the model's reasoning. The restricted R3 fact-bootstrap 95% interval was 1.1–20.4%, so its lower bound missed the 2% threshold. Restricted R2 had 0/206 outdated answers. See [errors by fact](../paper/dev/tables/per_fact.md).

For [134 matched Gemini R3 pairs per arm](../paper/dev/tables/h3_r3.md) with the current value present, M-a1 and M-b each reduced 9 outdated answers to zero. M-a1 averaged 1 call versus 2.12 for M-b, which used 2.2 times baseline tokens. Both change intervals reached zero. M-a2 rose from 6.7% to 9.0%. Across [all 168 pairs](../paper/dev/tables/h3_r3_all_answers.md), M-a1 and M-b still left 13.1% and 13.7% outdated respectively.

At [R1](../paper/dev/tables/mitigations_r1_descriptive.md), M-c reduced 17.9% outdated to zero across 252 pairs, with 13.1% refusals. Filtering depends on accurate dates. The [language analysis](../paper/dev/tables/h2.md) uses paired McNemar tests with Holm correction, without fitting the planned mixed model. Neither contrast established higher staleness than English. Shared facts, English-only evidence, incomplete arms and dev tuning limit generalization.

## Regenerating dev tables and figures

With an existing synced environment and the local scored dev directories, run from the repository root into a fresh output directory. This is a report-only command, documented here but not executed during the audit.

```sh
uv run --offline --no-sync policydrift paper --manifest paper/runs.dev.yaml --out analysis_tmp/dev-evidence
```

Compare the generated results.md, tables and figures with [paper/dev](../paper/dev/). The [CLI](../src/policydrift/cli.py) reads existing answers.jsonl, scores.jsonl and run metadata through the loader. Those run directories are untracked. A clean clone supports inspection of the published rows and tables, but the CSV omits the current-value flag, cache status and latency needed for full regeneration. No new inference is needed when the scored inputs are available.
