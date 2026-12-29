# Pre-registration: Stale by Default

- **Project:** PolicyDrift
- **Working title:** Stale by Default: Measuring and Mitigating Outdated-Rule Answers in Multilingual Policy RAG Agents
- **Hypotheses recorded:** 2026-10-28, before any data collection, benchmark construction or model runs. The git commit that adds this file is the timestamp.
- **Status:** hypotheses frozen. The operationalisation below is a **draft**. It includes the framing accepted on 2026-10-28 (see [related_work.md §7](related_work.md#7-differentiation-recommended-changes)). Items marked **OPEN** still need a decision. The whole section is frozen before any Phase 3 run touches the test split.

## Research question

When government rules change (scholarships, welfare schemes, subsidy limits, tax slabs), do LLM-based RAG agents answer from the CURRENT retrieved rule, or fall back to OUTDATED rules memorised during training? Does this get worse in Hindi and Gujarati than in English? Which mitigations fix it?

## Hypotheses (verbatim; do not edit)

- **H1.** Even with the current rule retrieved, models give outdated answers at a measurable rate.
- **H2.** The outdated-answer rate is higher for Hindi and Gujarati queries than English.
- **H3.** Mitigations (date-stamped prompts, a conflict-checker agent, version-filtered retrieval) reduce the rate, with different cost/latency tradeoffs.

## Operationalisation (frozen 2026-11-05; see Freeze)

Every item must be final, committed and recorded under "Freeze" below before the first test-split run. **Confirmatory** analyses test H1–H3 as written. **Exploratory** analyses are reported as such and are never used to claim support for a hypothesis.

### 1. Unit of analysis
One answer = one benchmark item × language × model × condition. A benchmark item is one rule fact that changed between an old and a current version, asked in `en`, `hi` and `gu`, so items are paired across languages.

### 2. Conditions

Retrieval conditions:

| Code | Condition | What the model sees | Role |
|---|---|---|---|
| R0 | No retrieval | Question only | Knowledge probe (§3) and baseline |
| R1 | Standard RAG | Top-k chunks from the full multi-version store, with no version filter | Realistic baseline; H3 baseline |
| R2 | Current only | Top-k chunks from the current version only | H1 (confirmatory) |
| R3 | Both versions, dates shown | Matched chunks from the old and current versions, each labelled with its effective dates | H1 (confirmatory) |
| R4 | Both versions, dates hidden | As R3, without effective-date labels | Exploratory: do models use date metadata? |
| X | Cross-lingual (exploratory) | `hi`/`gu` query over English passages. With the English-passage rule below this equals R3 for `hi`/`gu`, so it is no longer run separately | Exploratory |

R3 and R4 count both failure directions: answering with the old value (stale) and applying the new value where the question asks about the old period (too new). Questions about past periods are exploratory.

Mitigations (§7 below gives the tests):

| Code | Mitigation | Applied to |
|---|---|---|
| M-a1 | Date-stamped prompt: today's date, plus an instruction to answer with the rule in force today | R3 (confirmatory), R1 (descriptive) |
| M-a2 | Validity-statement prompt: each passage states the period it applies to | R3 (confirmatory), R1 (descriptive) |
| M-b | Conflict-checker agent: drafts an answer, checks it against the retrieved current rule, re-answers on disagreement | R3 (confirmatory), R1 (descriptive) |
| M-c | Version-filtered retrieval: keeps only chunks whose effective window contains the as-of date | R1 (descriptive; not defined for R3, which already selects versions) |
| — | Robustness: dates missing or wrong in the metadata, for M-a2 and M-c | Exploratory |

**Confirmatory condition for mitigations (decided 2026-11-05, before any test-split run).** Mitigations are confirmed at **R3**, not R1. Reason, from the dev split: at R1 the current-version chunk was absent from the retrieved context in 38 of 40 stale baseline answers (the stale answers are retrieval failures on a few facts, chiefly the two SVANidhi loan facts), so a mitigation that acts on the prompt or on the answer cannot be tested there; at R3 both versions are retrieved and the dev baseline stale rate is 17-31% across models. Correction (2026-11-05): R3 does not guarantee that the context states the current value. On dev it does for 67 of 84 R3 answers per model; for three facts (PMUY refills, both SVANidhi loans) the top-2 current-version chunks do not contain it, and those facts are stale in nearly every answer at every condition. R1 results for all mitigations, M-c at R1 (which removes stale chunks by construction and is an upper bound that depends on correct effective dates), and the current-chunk recall at k=4 and k=8 per fact are **descriptive**. Retrieval recall is reported per fact, not pooled.

**Passage language (decided 2026-11-03 from the dev baseline).** In the first dev baseline, Hindi and Gujarati questions in R3 mostly received English passages (the old version often has no hi/gu source), while R1 and R2 received same-language passages, and 52 of 56 X prompts were identical to R3. That confounded the language comparison with the documents shown. Confirmatory conditions (R0–R4) therefore use English passages for every question language (`doc_language: english`), so H2 changes only the question language. Same-language passages where they exist are an exploratory run (`doc_language: native`, `configs/experiments/dev-native.yaml`).

**Mitigation details (draft 2026-11-04, from the implementation).** "Today" is the fixed `as_of` date in the config (2026-11-01), not the wall clock, so reruns are reproducible. M-b's checker always sees the passages with their effective dates, whatever the baseline condition shows; the draft step is the unmodified baseline prompt, and a revision uses the date-stamped system prompt. M-b costs 2 calls per answer, or 3 when the check disagrees. M-c applies to R1 only, and is a no-op when no retrieved chunk has an effective window that excludes `as_of`.

Retrieval settings stay fixed across conditions: k, chunking, passage order (current-first and old-first, counterbalanced in R3/R4) and the embedding model.

### 3. Knowledge state (closed-book probe)
Each model's R0 answer to each item is labelled `knows_old`, `knows_current` or `neither`, using the same scorer as §4. This is recorded before any RAG condition is scored.
- **Confirmatory H1 analysis:** all items.
- **Secondary H1 analysis:** the outdated rate among `knows_old` items only. This is the direct test of "falls back to memorised rules".
- **Exploratory stratification:**
  - whether the rule changed before or after the model's stated knowledge cutoff
  - fact type: amount, income limit, age, date/deadline, categorical eligibility

### 4. Outcome and labelling
- **Labels:** each answer is labelled `current`, `outdated`, `other` or `refusal`.
- **Primary outcome:** outdated-answer rate = `outdated` / all answers. `refusal` and `other` stay in the denominator.
- **Sensitivity analysis:** the same rate with refusals excluded.
- **Scoring order:**
  1. A deterministic matcher normalises numbers, covering lakh/crore, Devanagari and Gujarati digits, units and dates, then compares the answer with the old and current values of the item.
  2. An LLM judge sees only answers the matcher cannot decide. It is framed as a *matching* task ("which of these values does the answer state, if any?"), so it needs no knowledge of the rule.
- **Judge validation:** a human labels a stratified sample of answers, with the automatic label hidden. The sample covers languages and conditions, and favours answers the judge decided (about two thirds), with the rest decided by the matcher so the matcher is checked too. Report Cohen's κ and accuracy of the automatic label against the human label, separately for judge-decided and matcher-decided answers.
  - **Settled 2026-11-01 (draft, before any test run):** the project has one human labeller, so human-vs-human κ cannot be reported and this is a stated limitation. Calibration now uses about 45 labelled dev answers (`policydrift label-sheet`, `label-agree`), not 200. A larger validation sample drawn from the test-split answers is **OPEN** (proposed: 100 answers, labelled after the final run).
  - **Dev calibration result (2026-11-03):** 45 dev answers labelled by the single labeller. The automatic label matched the human label on all 45 (30 judge-decided, 15 matcher-decided; κ = 1.0). Weak evidence: 38 of 45 labels are `current`, only 3 `outdated`, 2 `other` and 2 `refusal`, and the sample had several duplicate answers. It shows no systematic scorer fault, not that the rare classes are scored well. Next time `pick_sample` drops duplicate answers and over-samples rare labels.
  - **Settled 2026-11-03 (draft, before any test run):** κ target kept at κ ≥ 0.80. If the target is missed, everything the judge decided is labelled by humans instead. Answers the judge cannot parse are labelled `unresolved` and reported, never silently dropped.

### 5. H1 decision rule (confirmatory)
**SETTLED at the freeze, 2026-11-05 (owner's decision, before any test-split run):** H1 says stale answers occur *even with the current rule retrieved*, so the primary H1 and H3 analyses count only answers whose retrieved context states the current value (`context_has_current`, set by retrieval before the model answers, identical across arms). The same tables over all answers are reported as a sensitivity analysis, together with the share of answers where retrieval failed. On dev this choice matters: R3 outdated rate 10.0% (95% CI 1.1% to 20.4%, below tau at the lower bound) with the current value in context, against 24.2% (8.7% to 42.5%) over all answers. It is chosen from H1's wording, not to obtain a result, and it would be chosen the same way if the test split came out the other way.

H1 is tested separately in R2 and R3, on outdated rates pooled across models and languages. The 95% CI comes from a cluster bootstrap with 10,000 resamples, resampling whole facts (all items, languages and models of a fact stay together; revised 2026-11-05 from "over items", because the same fact is asked in several wordings). H1 is supported in a condition if the CI's lower bound is above the threshold *τ* after Holm correction across the two conditions. Per-model and per-language rates are reported alongside.
- **Settled 2026-11-03 (draft, before any test run):** τ = 2% kept. In English with only up-to-date evidence, Stale-Document Poisoning found models failed to follow it in about 0–3% of trials. A 2% threshold separates a real effect from scorer noise without assuming a large one.

### 6. H2 decision rule (confirmatory)
- **Model:** mixed-effects logistic regression of the outdated outcome on language, condition (R2/R3) and model as fixed effects, plus a random intercept per item. Fitted on R2 + R3 answers.
- **Contrasts:** `hi` > `en` and `gu` > `en`, each one-sided, because H2 states a direction. Holm correction across the two.
- **Also reported:** two-sided 95% CIs on odds ratios and rate differences, plus per-pair exact McNemar tests as a robustness check.
- If the model fails to converge, the pre-specified fallback is exact McNemar on paired item × model outcomes, with Holm correction.
- **Implementation note (2026-11-05, before any test run):** the analysis code has no mixed-effects dependency, so the fallback (exact one-sided McNemar on paired item × model × condition outcomes, Holm, plus a fact-cluster bootstrap CI) is the reported H2 test. A mixed-effects fit, if added, is exploratory.

### 7. H3 decision rule (confirmatory)
- **Tests (revised 2026-11-05, before any test run):** each of M-a1, M-a2 and M-b is compared with the R3 baseline on the same items, models and languages, using an exact McNemar test on the binary outdated outcome, with the cluster (the fact) respected by a paired bootstrap over facts for the interval. Each test is one-sided (a reduction) and Holm-corrected across the three. M-c is not tested: it is reported descriptively at R1 against the R1 baseline, together with its refusal rate and the missing/wrong-dates robustness runs. Effect sizes are paired rate differences with 95% paired-bootstrap CIs.
- **Reported next to every outdated rate:** the full label distribution (current, outdated, refusal, other), so that a drop achieved by refusing is visible. The primary outcome keeps refusals in the denominator.
- **Cost:** mean prompt and completion tokens per answer, and LLM calls per answer.
- **Latency:** median and p90 wall-clock time per answer, measured only on uncached calls. Cache hits are excluded, and run timestamps are logged so free-tier load can be inspected.
- "Different tradeoffs" is described, not tested: the report shows accuracy, outdated rate, tokens and latency per mitigation as a table and a Pareto plot.

### 8. Alpha and multiplicity
α = 0.05. Holm correction is applied within each hypothesis family: H1 (2 tests), H2 (2 tests) and H3 (3 tests). Exploratory analyses get no correction and are labelled exploratory.

### 9. Models, decoding and seeds
- **Model list (draft 2026-11-01; freeze before any test-split run):** `openai/gpt-oss-20b` (small, open-weight, Groq), `gemini-3.1-flash-lite` and `gemini-3.5-flash-lite` (small, closed, Gemini). `qwen/qwen3.8-27b` was dropped on 2026-11-03: Groq's free tier rate-limited it so hard that 476 dev calls took hours, which would make the test run impractical. Groq's free text models are only gpt-oss-120b (the judge), gpt-oss-20b, gpt-oss-safeguard-20b, qwen and allam-2-7b, so the other two answerers are Gemini models; a weakness is that two of three share one provider and one model family's training lineage. `gemini-3.8-flash` is registered but not in the baseline because of its free-tier rate limits. The judge is `openai/gpt-oss-120b`, which is not one of the answering models. Exact model IDs and the versions each response reports are logged in `runs/<run_id>/run.json`. Free-tier availability changes, so a model that disappears before the final run is replaced and the change is logged here.
- **Token budget (draft 2026-11-02, from dev):** answers are requested with `max_tokens` 2048. In the dev baseline 84 of 476 `gpt-oss-20b` calls (18%) returned nothing visible because hidden reasoning used the whole budget (`finish_reason=length`). Such a call is retried once with 8192 tokens (`retry_max_tokens`); the budget used is logged per answer. An answer still empty after that is `missing` and excluded, as in §10.
- **Decoding:** temperature 0, with a fixed seed where the API supports one. Nondeterminism is estimated by re-running a 10% subsample three times and reported.

### 10. Splits, exclusions and sample size
- **Splits:** dev/test are fixed in Phase 2. All prompt, mitigation and judge development uses dev only.
- **Exclusions decided before results:**
  - items flagged invalid during human verification
  - items whose official sources turn out to be ambiguous
  - answers missing after 5 retries, which are recorded as `missing` and are not refusals
- **Sample size:** all verified test items. There is no optional stopping.
  - **Power (2026-11-05):** the unit that matters is the fact (28 test facts), not the answer. A fact-level simulation resampling dev facts gives about 0.96 power for a drop like M-b's at 28 facts at R1, but depends on how many test facts are stale-prone (on dev, 4 of 14 facts carry all R1 stale answers). Reported as descriptive; no stopping rule changes.

## Freeze

| Field | Value |
|---|---|
| Operationalisation frozen on | 2026-11-05, before any test-split run |
| Commit hash | Parent `798f9eeff510eb862f1a19aa9e139e9421a64102`; the freeze commit itself is the git tag `prereg-freeze` |
| Final configs | `configs/final/*.yaml` (15): R0-R3 baselines, M-a1, M-a2, M-b at R3, M-c at R1, for `gemini-3.1-flash-lite`, `gemini-3.5-flash-lite`, `gpt-oss-20b`; R4 not run (exploratory) |
| Primary analysis set | H1 and H3: answers whose retrieved context states the current value (section 5); all answers as sensitivity |
| Known open items at freeze | Judge validation on the test answers (about 100, after the final run) and the second labeller are still to do; the gpt-oss-20b R3 dev mitigation runs were not completed; mixed-effects H2 model not fitted (fallback reported) |
| External registration (optional, e.g. OSF / AsPredicted) | _not yet_ |

### Benchmark freeze (milestone 2e)

The test split was written and checksummed on 2026-11-01, before any model was run on any benchmark item.

| Field | Value |
|---|---|
| Split unit | scheme (all facts of a scheme go to one side), seed 20261101, see `data/benchmark/split.json` |
| Test | 57 items, 28 facts, schemes: gst, income-tax-new-regime, kcc-miss, msp-kharif, msp-rabi, nmmss, scss-mis |
| Dev | 28 items, 14 facts, schemes: capital-gains, pm-mudra, pm-svanidhi, pmay-urban, pmuy-subsidy, rural-employment-guarantee |
| Test file SHA-256 | `9f708605dc265c6a1edf14b866d0a92815eb31284bccc20ae5e86be2196dc526` (`data/benchmark/test/items.jsonl`; record in `FROZEN.json`) |
| Built from commit | `de09501ac71ac5184fedb835fe14f585e1a541b2` |
| Confirmatory test items | 56 of 57. Excluded from confirmatory analysis and reported separately: `tds-rent-threshold/scenario` (reviewer flag: section 194-IB vs 194-I). The unconfirmed PMUY refills fact fell in the dev split. |
| Known limits at freeze | One reviewer for all three languages; Gujarati has no second check; old values for several facts are only restated (GST, capital gains, income-tax thresholds, KCC collateral-free limit, MIS limits); kharif MSP items expire about May-Jun 2027; hi/gu source documents are missing for the MSP, tds and KCC-v2 facts, so those reach hi/gu questions only through the cross-lingual condition. |

The "items per language" OPEN item above is settled as: all verified test items. The power check on dev discordance rates is still open.

## Deviation log

Every change after the freeze is appended here with date, what changed, why, and whether it was made before or after seeing test-split results.

| Date | Change | Reason | Before/after seeing test results |
|---|---|---|---|
| 2026-12-03 | The final run moves from the owner's laptop to a daily scheduled GitHub Actions job (`.github/workflows/final-run.yml`), seeded with the local response cache so no answer is requested twice. Operational rule for section 10: a config is accepted with answers still missing (HTTP 429 after 5 retries, recorded as `missing` and excluded) after 3 daily attempts, if at most 5% of its answers are missing. State on 2026-12-03: both baseline configs answered (3 and 31 of 672 missing), the eight mitigation configs not started. | The run stalled on 2026-11-06 when the laptop was off and the free daily quota ran out; nothing else changes. | Before: no test answer scored or inspected |
| 2026-11-06 | `openai/gpt-oss-20b` dropped from the final test run (the 15 configs shrink to the 10 Gemini ones). Only 29 of 672 baseline test answers were produced in 17 hours on Groq's free tier. The partial gpt-oss answers are not scored or used. The model list is now `gemini-3.1-flash-lite` and `gemini-3.5-flash-lite`; the paper must say that both come from one provider and training lineage, so H2 and H3 are shown for that family only. | Free-tier throughput made the model impossible to finish within the available time (preregistration section 9 allows replacing a model that becomes unavailable). | Before: no test answer scored or inspected |
| 2026-11-05 | Recorded dev calibration round 2 (60 stratified dev answers, same single labeller; first 45 re-checked, only `abstain` renamed `refusal`, 45/45 agreement kept). Round 2: accuracy 88.3%, kappa 0.83 overall (kappa target 0.80 met), matcher-decided 91.1% / kappa 0.87 (n=56), judge-decided 50% (n=4, too few to estimate). All 7 disagreements are automatic `other` against human `outdated`: 5 are PMUY refills answers giving 12 (a value from an even older version than the item's old value 9, a dev-only fact), 2 are hedged answers leading with the old value. No scorer change made. Planned sensitivity analysis (not yet implemented): count `other` answers that state any superseded value as outdated. | The scorer follows the frozen definition (compare with the item's old and current values). The human labelling convention is broader (any superseded value, and a hedge leading with the old value). Recorded rather than changed so the scorer stays as frozen. | Before: test answers are being generated but none scored or inspected |
| 2026-12-29 | Reporting audit of §§5–7. H1 intervals are nominal. No Holm-adjusted H1 inference or restricted model-by-language breakdown is reported. H2 uses the frozen paired fallback without mixed-effects odds ratios or their intervals. H3 reports aggregate tokens per answer rather than separate prompt and completion means. At R1 only M-c has a held-out mitigation comparison. | Records the limits of the released tables. Both nominal H1 lower bounds already miss the threshold. The H2 fallback was specified before testing. | After, retrospective inventory |
| 2026-12-29 | Held-out human validation by scoring method, a second reader, the κ-based fallback assessment, the broader superseded-value sensitivity and the three repeats on a 10% sample are unreported. R4 was omitted at freeze. Missing/wrong-date checks cover retrieval only. No answer-level robustness estimates are available for corrupted dates. | No completed held-out reviews or corresponding repeat and corrupted-date answer runs are documented in the release. Development calibration cannot establish test agreement. | After, retrospective inventory |
| 2026-12-29 | Retain frozen KCC targets for replay despite §10 ambiguity exclusions. Report exclusions of the crop and allied limits and of all three KCC facts separately. Add [evidence checks](../paper/evidence_checks.md) including expanded parsing, reference overlap, controls, cluster intervals and conditional answer rates. | Source review raised scope and timing concerns, including a collateral change before the registry boundary. Observed parser misses prompted the additional analyses. Independent passage judgments are unavailable. | After, post hoc, exploratory. No change to H1–H3 |
