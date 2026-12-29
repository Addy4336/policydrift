# When Does a Matching Number Count as Evidence?

## Auditing retrieval checks for questions about changing government rules

*Post hoc, exploratory analysis of frozen PolicyDrift retrievals. Independent passage judgments and held-out answer validation are unavailable.*

### Abstract

Evaluations of retrieval-augmented generation often need to know whether the right evidence was retrieved. Two inexpensive checks are common. One looks for the expected answer in the retrieved text. The other looks for a passage that a curator marked as evidence. We compare them on questions about numerical Indian government rules that changed, asked in English, Hindi and Gujarati over English sources. On 168 held-out queries with passages from two rule versions, the checks accept the same share of queries (56.5%) yet disagree on 36 (21.4%). We show that this equality is a coincidence. It depends on a parser that cannot read "Nil" or spelled-out numbers. Once it can, the number check accepts every query that the reference check accepts, and disagreement falls to 18 queries (10.7%, 95% interval 2.4–21.8% resampling facts). We explain why: when curated evidence must contain the answer, a complete answer check can only err by accepting more. The remaining 18 queries span six facts. A matching number could refer to a different rule or occur in supporting evidence outside the curated set. Without independent judgments we cannot estimate the frequency of either explanation. These inclusion rules select different subsets of the same answers, changing the measured outdated-answer rate from 6.8% under the original parser to 5.8% after expansion and 4.2% under curated references.

### 1. Introduction

A user asks for the current tax rate on ice cream. The retriever returns a table in which chocolate, almonds and condensed milk are all taxed at 5%, but the ice cream row is in the next passage. A check that searches for "5%" records a success. Now suppose the user asks about ultra-high temperature milk. The retriever returns the correct row, which gives the rate as "Nil". The same check records a failure.

These errors matter beyond retrieval scores. Studies of outdated answers often report a rate *given that the current rule was retrieved*. The check that decides what was retrieved also decides which answers enter that rate.

Prior work already shows that answer strings can match irrelevant text (Zaheer et al., 2022; Najm et al., 2026), that curated evidence is often incomplete (Yuan et al., 2026; Kochergin and Konovalov, 2026), and that the choice of annotation can reorder systems (Silva et al., 2026). We do not claim to discover either problem. We ask a narrower question: when the two checks disagree, what does the disagreement tell an evaluator?

**Contributions.**

1. A containment result. If every curated passage contains the answer in a form the answer check can read, the answer check accepts every query that the reference check accepts. Disagreement then equals the difference in coverage, and equal coverage implies identical decisions (Section 4).
2. A case study in which the apparent finding of equal coverage with different evidence is traced to the number parser, using controls for spelling, units, version, depth and unrelated passages (Sections 5 and 6).
3. A sensitivity analysis of conditional answer rates on 42 benchmark facts from 13 Indian schemes, with questions in three languages and verbatim source quotations. The held-out analysis uses 28 of those facts.

### 2. Research questions

- **RQ1.** How often do an answer-number check and a curated-reference check disagree?
- **RQ2.** How much of that disagreement comes from the number parser?
- **RQ3.** Which facts account for the remaining disagreements, and what can we infer without passage judgments?
- **RQ4.** How does the disagreement vary with retrieval depth, value type and dataset split?

These questions were formed after the held-out results were seen. They are separate from the hypotheses of the preregistered study that produced the data (Section 9).

### 3. Related work

**Answer occurrence as relevance.** Dense Passage Retrieval popularised scoring a passage set by whether it contains the answer (Karpukhin et al., 2020). Zaheer et al. (2022) note that this admits false positives and score gold evidence passages in its place. Najm et al. (2026) is the closest study to ours. They audit answer-string labels by hand in Arabic and Malay retrieval and find that many matches, especially years and small numbers, are not evidence. We add the interaction between the two checks and the role of the parser. We study rules that changed over time.

**Incomplete evidence labels.** Test collections have long had to cope with missing and varying judgments (Voorhees, 2000; Buckley and Voorhees, 2004). Yuan et al. (2026) show that facts repeated within long documents make single-location scoring underestimate recall. Kochergin and Konovalov (2026) show that treating contexts without a gold document as unanswerable becomes less accurate as retrievers improve. Silva et al. (2026) show that annotating one passage per query can change the order of retrieval systems. Ghosh et al. (2026) find that support-aware labels change retrieval rankings without reliably improving later decisions.

**Sufficiency, attribution and numerical claims.** Joren et al. (2025) ask whether a context is sufficient to answer. Gao et al. (2023) evaluate citations separately from correctness. Aly and Vlachos (2024) verify claims against table cells, which addresses the row-binding problem that a value search ignores.

**Rules that change.** Yao et al. (2026) require evidence that has the right authority, is in force on the relevant date and supports the answer. Cymbler et al. (2026) evaluate date-applicable French tax law. Ouyang et al. (2025) and Ahmed et al. (2026) study the effect of outdated documents on answers. Marjanović et al. (2024) study conflicts among facts with differing dynamicity. Orynbek et al. (2026) build a multilingual pipeline that handles time and conflict. Singh (2026) compares parsing, chunking and embedding choices on Indian regulatory documents. We found no study that compares the two retrieval checks on versioned Indian rules, but our search was not exhaustive.

### 4. Definitions

Let *f(q)* be the fact that query *q* asks about, *v(f)* its current value, *G(f)* the set of passages curated as evidence for that value, and *C(q)* the retrieved passages.

**Number check.** *N(q) = 1* if some passage *p* in *C(q)* satisfies *m(p, v(f(q))) = 1*, where the matcher *m* parses numbers from the text and compares them with the value. It does not check what the number refers to.

**Reference check.** *R(q) = 1* if *C(q)* contains at least one passage in *G(f(q))*.

Let *n₁₁*, *n₁₀*, *n₀₁* and *n₀₀* count queries by *(N, R)*, with *n* in total. Disagreement is *D = (n₁₀ + n₀₁)/n*. Coverage is *cov(N) = (n₁₁ + n₁₀)/n* and *cov(R) = (n₁₁ + n₀₁)/n*.

**Proposition (containment).** Suppose *m(p, v(f)) = 1* for every fact *f* and every *p* in *G(f)*. Then *R(q) = 1* implies *N(q) = 1*. Consequently *n₀₁ = 0* and *D = cov(N) − cov(R)*, and equal coverage implies that the two checks accept exactly the same queries.

*Proof.* If *R(q) = 1*, some *p* in *C(q)* lies in *G(f(q))*. By assumption *m(p, v(f(q))) = 1*, so *N(q) = 1*. The remaining statements follow by substitution. ∎

The proposition is elementary, but it changes how the counts should be read. Curation guidelines often require the quoted evidence to state the answer, as ours do. In that setting a reference-only case is evidence of a matcher failure. It says nothing about retrieval quality.

A number-only case has at least two possible explanations.

- **Value collision.** The number in the passage refers to something else.
- **Unlisted evidence.** The passage states the rule but was not in *G(f)*.

A context may contain both, or only partial or superseded evidence. Counts alone cannot establish whether the context supports the answer.

### 5. Data and methods

**Facts and questions.** Each fact has a benchmark earlier and current value with quotations from official releases. The corpus holds 440 passages from 66 releases, of which 247 are in English. The registry lists 14 schemes, 13 of which contribute facts. The held-out split has 28 facts from seven schemes and 56 eligible question wordings (the flagged rent-threshold scenario was excluded from 57) in three languages, giving 168 queries. The development split has 14 facts from six schemes and 84 queries. Schemes do not cross splits. One person reviewed the questions, and the Gujarati wording has not been independently checked.

**Retrieval.** We use exact cosine search with multilingual E5-base. **R1** returns four passages from the English corpus. **R2** returns up to four from the target scheme's current version. **R3** returns up to two from each of the two versions. R2 and R3 use benchmark metadata that a deployed system would not have. Retrieval is identical for both answering models in the original study, so each query counts once.

**Matchers.** The *digits* matcher is the original parser. It reads digits, Indian digit grouping and multipliers such as lakh. The *words* matcher adds English number words and "Nil". Successive variants add a unit cue (zero words exempt), the target scheme and version, and one of two rare attribute prefixes within 200 characters before or 60 after the value. We wrote the variants after seeing which cases failed, so their results are diagnostic. They are not estimates for new data.

**Uncertainty.** Queries about one fact share passages, translations and answers. Intervals come from 10,000 bootstrap resamples of whole facts (seed 20261229), and we also report resampling of schemes. With only seven and six schemes, scheme intervals are rough. We report no significance test between the checks.

**Unrelated-passage controls.** For each fact we take the contexts retrieved for other schemes' questions and drop any that contain a passage from the fact's scheme. We count each unordered passage set once per target fact. A match measures cross-scheme occurrence. Scheme tags alone cannot rule out a passage discussing multiple schemes. We also compute, for all 42 facts, the share of English passages from other schemes that contain the value.

**Passage judgments.** The proposed blinded review covers 146 R3 fact–passage pairs and 20 additional audit pairs. Independent judgments are unavailable. We report neither adjudicated error rates nor reviewer agreement. In Table 1, κ measures agreement between algorithms.

### 6. Results

![Agreement between retrieval checks](evidence_checks.png)

**Figure 1.** The reference-only cases disappear when the parser recognises number words and “Nil”. The [evidence report](evidence_checks.md) gives the counts, uncertainty intervals and control analyses.

**RQ1: disagreement with the original parser.** Table 1 gives the counts for held-out queries.

| Retrieval | Matcher | Both | Number only | Reference only | Neither | Disagree | κ | Jaccard |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R1 | digits | 74 | 14 | 15 | 65 | 17.3% | 0.65 | 0.72 |
| R1 | words | 89 | 14 | 0 | 65 | 8.3% | 0.83 | 0.86 |
| R2 | digits | 135 | 6 | 15 | 12 | 12.5% | 0.46 | 0.87 |
| R2 | words | 150 | 6 | 0 | 12 | 3.6% | 0.78 | 0.96 |
| R3 | digits | 77 | 18 | 18 | 55 | 21.4% | 0.56 | 0.68 |
| R3 | words | 95 | 18 | 0 | 55 | 10.7% | 0.78 | 0.84 |

**Table 1.** Held-out queries (n = 168 per row).

With digits only, both checks cover 95 of 168 R3 queries. The match is fragile. Resampling facts gives a 95% interval of −17.3 to 15.8 points for the difference in coverage, and only 3.2% of resamples reproduce exact equality. The R3 disagreement interval is 8.3–36.3% by fact and 7.4–34.1% by scheme.

**RQ2: the parser.** The 18 R3 reference-only cases are six queries for each of three facts, whose sources say "Nil", "nine lakh" and "four years". The expanded parser matched every curated current passage across all 42 facts. With the words matcher, no reference-only case remains in any retrieval condition on either split, as the proposition predicts. Number coverage rises to 67.3%, reference coverage stays at 56.5%, and the difference of 10.7 points is the entire disagreement.

Adding a unit requirement leaves R3 unchanged but creates 38 reference-only cases in R2, because price tables put the unit in a heading. The entity-window variant removes most number-only cases in R3 but creates 11 reference-only cases. Stricter matching exchanges one error for the other.

**RQ3: what remains.** Six facts account for all 18 number-only queries. Eight concern ice cream, four the senior interest threshold, two each the allied and short-term KCC limits, one the collateral threshold and one almonds. All 18 have a match within the target version. A neighbouring GST row could explain a hit even there. A summary elsewhere in the release could also supply valid evidence. Development has 16 number-only queries across four facts. Neither split has an adjudicated breakdown.

**RQ4: depth, value type and split.** In unrestricted search with the words matcher, disagreement falls from 11.3% at one passage to 1.2% at twenty, as reference hits rise from 45 to 146 of 168. Averaging across held-out facts after deduplicating passage sets, the cross-scheme match rate rose from 13.2% to 16.3% in R1 and from 11.5% to 14.9% in R3. This control cannot estimate the proportion of unsupported answers. The median share of other-scheme English passages matching the expanded parser was 0.4% for rupee amounts (27 facts, median 1/241), 7.6% for counts and durations (7) and 10.4% for percentages (8).

We also compare BM25 and E5 at depth four on 56 English questions using the same English corpus. Reference-only cases fell from six to zero for BM25 and five to zero for E5. Number-only counts remained at three and two respectively.

### 7. Sensitivity analyses

All values are for R3 on held-out queries, given as digits then words.

- **Distinct evidence.** The [original supplement](measurement.md) counts 128 fact and ordered-passage combinations, with 28 disagreements (21.9%) for digits. Ignoring order gives 88 distinct fact and passage sets. Disagreement is 18/88 (20.5%) for digits and 12/88 (13.6%) for words.
- **Unresolved Kisan Credit Card changes.** The [source review](../docs/kcc-adjudication.md) challenges the crop subsidy amount and distinguishes the allied benefit ceiling from a loan sanction limit. Excluding those two facts gives 32/156 disagreements (20.5%) with digits and 14/156 (9.0%) with words. The collateral waiver threshold is supported, but implementation was required by 1 January 2025, before the registry boundary of 29 May 2025. We therefore treat all three changes as unresolved for this comparison. Excluding all three leaves 31/150 (20.7%) and 13/150 (8.7%). All primary tables retain the frozen targets.

- **Schemes.** Leaving out one scheme at a time gives 15.6–25.0%, then 6.7–12.5%.
- **Languages.** Disagreement is 11, 12 and 13 of 56 queries in English, Hindi and Gujarati, then 5, 6 and 7. The queries are translations of one another and the differences are too small to interpret.

**Date metadata.** The version filter relies on correct dates. In the original R1 filter stress test, seed 20261101 masked 26.3% of English passages at a 25% target. Missing and wrong dates admitted expired passages in 82 and 94 contexts respectively. We repeated the retrieval-only check with seeds 0–999. Expired passages then appeared in a median of 92 of 168 contexts, with a central 95% range of 37–140. Reopening closed windows and closing open ones gave a median of 108 (50–148). These ranges describe variation across masks. No answers were generated under corrupted dates.

### 8. Implications for conditional answer metrics

*This section uses automated answer labels that no human has validated on the held-out split. It illustrates selection only.*

The original study conditioned on a match to the benchmark number. Each row below selects from the same 336 baseline R3 answers.

| Cases included | Outdated answers | Rate |
|---|---:|---:|
| Number check, digits | 13/190 | 6.8% |
| Number check, words | 13/226 | 5.8% |
| Reference check | 8/190 | 4.2% |
| All answers | 39/336 | 11.6% |

**Sensitivity to KCC.** Excluding all three KCC facts removes the entire five-answer difference in stale counts. The digits, words and reference filters then select 8/166 (4.8%), 8/202 (4.0%) and 8/176 (4.5%) respectively. The ordering of the last two rates reverses. We therefore draw no general conclusion about which filter yields a higher rate.

The digits, words and reference subsets span 17, 20 and 19 facts respectively. Of the 36 answer slots added by words relative to references, 26 were refusals, five current and five outdated. These 36 slots explain the numerator difference in the full sample. Whether those refusals were justified remains unknown.

### 9. Relation to the preregistered study

The [frozen results](test/results.md) use the original numeric flag. H1 missed the 2% lower-bound criterion even with nominal intervals (R3 lower bound 1.9%). The H2 paired fallback was inconclusive. H3 met the planned answer-level criterion for the date prompt M-a1 and checker M-b against baseline. For M-b the matched comparison was 13/189 to 3/189 (6.9% to 1.6%), with refusals rising from 13.8% to 15.9% and 2.2× token use. For each intervention five facts improved on net and none worsened. Exploratory sign tests excluding ties gave Holm-adjusted p = 0.0938 each. Facts share schemes. The [audit](../docs/publication-audit.md) establishes no checker superiority, language equivalence or causal role for memorisation. Both answerers belong to one Gemini family. See the [deviation log](../docs/preregistration.md#deviation-log).

### 10. Limitations

The held-out split has 28 facts from seven schemes, and six facts produce all remaining disagreement. The matcher variants were written with knowledge of the held-out failures. All passages are English and one embedding model ranks them, apart from the BM25 check on English questions. The proposition applies only where curated evidence must state the answer, so it does not cover answers that need calculation or several passages. Some releases describe proposals or restate earlier values, and neither check tests legal force. The reference sets were not built by searching for every supporting passage. Independent passage review remains outstanding.

### 11. Recommendations

1. Report the four counts, not two coverage rates. A reference-only case is a prompt to inspect the matcher.
2. Test the matcher on the curated evidence before use. It should accept every curated passage.
3. Estimate collisions with contexts retrieved for unrelated questions, and report them by type of value.
4. Judge number-only passages by hand. This separates errors of the two checks at low cost, because many queries share passages.
5. When a metric is conditional on retrieval, report it under each inclusion rule and list the facts that enter and leave.

### 12. Conclusion

Two checks that accept the same share of queries can appear to measure different evidence. In our data that appearance came from numbers written as words. After correction the checks are nested, and the disagreement that remains is one-sided and ambiguous. Resolving it takes a judgment about the passage, not a better summary statistic.

### Ethical considerations

The sources are public government releases. The benchmark is not legal, tax or financial advice, and some of its values are contested or provisional. The questions contain no personal data. A system that passes either check could still give a harmful answer about eligibility.

### Reproducibility

From the repository root with `src` on `PYTHONPATH`, run `python scripts/evidence_checks.py --final` for the [exploratory report](evidence_checks.md) and figure. The original [retrieval supplement](measurement.md) and [answer audit](audit.md) remain separate. Additional summaries (coverage resampling, language and scheme exclusions, and answer transitions) draw on the supplied Claude Science analysis outputs for revision `3f596a0`. Claude Science assisted with analysis and drafting. Codex assisted with editing and consistency checks.

### References

See the [project bibliography](../docs/references.bib) and [annotated literature review](../docs/measurement-literature.md).

### Appendix A. Matcher variants, R3 held-out

| Matcher | Both | Number only | Reference only | Neither |
|---|---:|---:|---:|---:|
| Digits | 77 | 18 | 18 | 55 |
| Words | 95 | 18 | 0 | 55 |
| Words + unit | 95 | 18 | 0 | 55 |
| Words + unit + current version | 95 | 18 | 0 | 55 |
| Words + unit + current version + entity window | 84 | 1 | 11 | 72 |

### Appendix B. Development split, R3

| Matcher | Both | Number only | Reference only | Neither | Disagree [95% interval by fact] |
|---|---:|---:|---:|---:|---:|
| Digits | 51 | 16 | 5 | 12 | 25.0% [7.1, 46.4] |
| Words | 56 | 16 | 0 | 12 | 19.0% [2.4, 39.3] |
