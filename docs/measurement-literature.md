# Numerical presence versus policy evidence

**When can we say a model saw the current rule?** A passage can contain the target tax rate in the row for a different product. Conversely, a release can state a zero rate as “Nil”. These cases matter whenever a paper reports how often answers are stale *given that retrieval succeeded*. Changing the test for retrieval success changes which answers enter that rate.

## Closest work

| Primary study | What it already establishes | Where the comparison ends |
|---|---|---|
| [Najm et al. (2026)](https://doi.org/10.3390/computers15120867) | **Closest study.** Manual review in Arabic and Malay retrieval exposes incidental answer matches, especially small numbers and years. | We compare two automatic checks on versioned rules and isolate the effect of parsing. |
| [Yuan et al. (2026)](https://arxiv.org/abs/2610.26401) | Repeated facts in long documents make single-location scoring undercount retrieval successes. | A second passage can repeat the same policy limit. |
| [Kochergin and Konovalov (2026)](https://arxiv.org/abs/2610.40966) | Missing relevance labels distort abstention evaluation as retrievers improve. | A missing reference alone cannot justify a refusal. |
| [Silva et al. (2026)](https://arxiv.org/abs/2610.31606) | Retrieval rankings depend on how many passages are annotated. | We hold the retrieved passages fixed and change the inclusion rule. |
| [Ghosh et al. (2026)](https://arxiv.org/abs/2608.26379) | Support-aware labels can change rankings without consistent downstream gains. | We measure selection among fixed answers. |
| Yao et al., [When the Correct Law Still Fails](https://aclanthology.org/2026.aacl-long.42/) (AACL-IJCNLP 2026) | The closest legal precedent separates authority, validity on the operative date and support for the answer. LawInForce-eCFR uses 805 US regulatory amendment pairs and 3,220 yes/no questions whose answers change across versions. | Their retrieval target already includes rule support. Our question is how often two inexpensive tests for that support select different cases when answers are numerical. |
| Joren et al., [Sufficient Context](https://proceedings.iclr.cc/paper_files/paper/2025/file/33dffa2e3d2ab74a783d1a8c292f66d9-Paper-Conference.pdf) (ICLR 2025, pp. 3–4) | They stratify generation errors by whether the context supplies enough information to answer. Their definition permits a plausible answer that is factually wrong. | A superseded notice alone could answer a question unambiguously yet fail the requirement to support the rule in force. Our two tests also depend on a known benchmark target. |
| Cymbler, Guez and Fabre, [Temporal Misgrounding in Legal RAG](https://proceedings.mlr.press/v356/cymbler26a.html) (ICML AI for Law workshop 2026) | FiscalQA Pro evaluates date-applicable French tax articles and scores answers with atomic checks including numerical tolerances. For almost all scored questions the current text lacks the gold value. | That design isolates version selection. Here the value can recur in unrelated provisions. We vary how retrieved evidence qualifies while holding the generated answers fixed. |

Three other evaluation traditions help locate the measurement error.

- **Answer occurrence.** [Karpukhin et al. (EMNLP 2020)](https://aclanthology.org/2020.emnlp-main.550/) measure whether a top-ranked set contains an answer span. Normalising numerals extends the forms that match, but two rows with identical values remain indistinguishable to a value-only test. [Zaheer et al. (NeurIPS 2022, §5.5)](https://papers.neurips.cc/paper_files/paper/2022/file/0a245311a23460d1846043d4156445d6-Paper-Conference.pdf) explicitly discuss false positives from incidental answer strings and evaluate gold evidence retrieval. The novelty claim here is limited to measuring the disagreement and its downstream impact in this setting.
- **Numerical verification.** [Aly and Vlachos (TACL 2024)](https://aclanthology.org/2024.tacl-1.89/) use table operations and logical inference to verify numerical claims in TabVer. This motivates checking the relation between a value and its row or heading. A policy reviewer must also establish which version and population the row covers.
- **Answer attribution.** [Gao et al. (EMNLP 2023)](https://aclanthology.org/2023.emnlp-main.398/) evaluate citation quality separately from answer correctness in ALCE. PolicyDrift's “cited” flag refers to a benchmark source in the retrieved context. It says nothing about whether the generated answer cites or follows that source.

## What PolicyDrift adds

The contribution is a paired audit of **how the evidence definition changes the measured stale-answer rate** for English, Hindi and Gujarati questions about changing Indian schemes. Prior work already distinguishes relevance, temporal applicability and support. The apparent equality of coverage comes from a parser that misses “Nil” and number words.

The [preregistered](preregistration.md) numerical check looks for the current target value anywhere in the retrieved passages. The exploratory source check requires the curated chunk ID, scheme, current version and verbatim quotation. It can miss a valid explanation elsewhere. R3 supplies passages from both versions with dates.

| Baseline R3 unit | Both checks | Number only | Source only | Neither | Total |
|---|---:|---:|---:|---:|---:|
| Query, digits | 77 | 18 | 18 | 55 | 168 |
| Query, words | 95 | 18 | 0 | 55 | 168 |
| Answer slots, digits | 154 | 36 | 36 | 110 | 336 |

With digits, each check passes 95/168 queries, yet they disagree on 36/168 (21.4%). The models saw identical retrievals, so counting both answers doubles every cell without adding retrieval observations. In the [held-out audit](../paper/audit.md), the numerical subset has 13/190 stale answers (6.8%) across 17 facts. The source subset has 8/190 (4.2%) across 19 facts. The [words variant](../paper/evidence_checks.md) accepts every curated passage across 42 facts and selects 13/226 stale answers (5.8%). Its remaining 18 disagreements are all number-only. Removing all three KCC facts leaves eight stale answers under each filter (166 digits, 202 words and 176 reference slots). The full baseline has 39/336 (11.6%). The same answers were scored throughout. The difference between conditional rates reflects selection and cannot be credited to a model improvement.

## Limits and validation

- **Disagreement cannot identify which check is right.** Both can pass when a qualification is missing or fail when a different passage expresses the rule in words. For example, a threshold alone leaves open whether equality qualifies. The [qualifier examples](qualifier_review.md) illustrate this distinction on development cases.
- **Review the evidence independently of the answers.** Following the [publication audit](publication-audit.md), blind reviewers to model outputs, arm and scores. Review all 128 distinct fact and ordered-passage combinations (88 ignoring order), including both agreement groups. Record support, insufficient evidence or conflict, with a span and a note on date, beneficiary, unit and condition. Until adjudication, report disagreement and coverage. Precision and recall for semantic support remain unknown.
- **Keep the scope explicit.** Eight minimum-support-price facts lack curated-source hits in R3. Excluding the two disputed KCC limits leaves 32/156 disagreements with digits. The collateral change also predates the registry boundary. Excluding all three leaves 31/150 with digits and 13/150 with words. Questions repeat facts within schemes, both answerers are Gemini variants and all passages are English. These observations cannot establish language equivalence, causal reliance on memory or checker superiority.

This targeted review covers answer occurrence, context sufficiency, numerical verification, attribution and versioned legal retrieval. It uses primary papers and proceedings linked above and in [references.bib](references.bib). It does not establish priority across all policy QA research. The evidence comparison is exploratory and leaves the [original hypotheses](preregistration.md) and missed H1 criterion intact.
