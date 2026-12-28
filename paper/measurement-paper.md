# Same Coverage, Different Evidence

## Measuring retrieval disagreement in multilingual Indian policy question answering

*Working research note · exploratory analysis of a frozen benchmark · no claim of human-validated semantic accuracy*

### Abstract

When evaluators say a retrieval system found a policy rule, they may mean that a passage contains the expected number or that the system retrieved a particular supporting record. We compare these definitions on 168 English, Hindi and Gujarati queries about 28 changing facts in seven Indian policy domains. With passages from two dated versions, each definition accepts 95 queries. Only 77 pass both checks. The definitions therefore disagree on 36 queries (21.4%) despite identical aggregate coverage. After excluding two contested credit-policy facts, disagreement persists on 32 of 156 queries (20.5%). Three facts with answers written as words or “Nil” account for every reference-only result. Conversely, repeated rates can match a different product. We recommend reporting the joint distribution of evidence checks and documenting the facts that enter and leave conditional evaluations. These results quantify disagreement between two automated measures. They cannot identify which passages a human would find sufficient.

### 1. Motivation

Suppose a retriever returns a tax table for a question about ice cream. A 5% rate for chocolate can satisfy a numerical search. A correctly retrieved row for UHT milk can fail the same search when it uses the word “Nil” for zero. The two errors can cancel in an aggregate success rate. An evaluation that then examines model answers only on successful retrievals can silently change its study population.

Earlier work already identifies the limits of answer occurrence. [Zaheer et al. (2022, §5.5)](https://papers.neurips.cc/paper_files/paper/2022/file/0a245311a23460d1846043d4156445d6-Paper-Conference.pdf) use gold evidence retrieval to avoid incidental string matches. [Joren et al. (2025)](https://proceedings.iclr.cc/paper_files/paper/2025/hash/33dffa2e3d2ab74a783d1a8c292f66d9-Abstract-Conference.html) study context sufficiency. [Yao et al. (2026)](https://aclanthology.org/2026.aacl-long.42/) distinguish legal authority, time and rule support. We examine a narrower problem. Given the same multilingual queries, the same ranked English passages and the same historical policy snapshot, how often do number occurrence and curated evidence retrieval select different observations? The [literature assessment](../docs/measurement-literature.md) situates the comparison in numerical verification and attribution research.

### 2. Data and methods

PolicyDrift pairs earlier and later values with dated government releases. The benchmark separates schemes between development and test. The held-out split has 57 reviewed question wordings. One rent-threshold scenario was excluded under an existing ambiguity flag, leaving 56 wordings in each of three languages. The resulting 168 query-language pairs refer to 28 facts. English evidence is held constant as the document language. Translating the query can change the retrieved ranking. One reviewer checked the questions. Independent review of Gujarati wording remains outstanding.

We replay exact cosine retrieval with the archived multilingual E5-base embeddings and the original chunk order. R1 searches the English corpus for four passages. R2 restricts the search to the target scheme and current version, with up to four passages. R3 selects up to two passages from each of the two specified versions and supplies version dates. R2 and R3 use benchmark metadata unavailable to a general search system. We verify ordered passage identifiers against the logged runs. Both answerers received the same retrieval for each query, so the primary unit appears once per condition. Wordings, translations and facts within a scheme remain dependent.

**Numeric match** uses the original parser to find the current benchmark quantity in any retrieved chunk, without binding it to an entity, date or table row. **Reference hit** requires a retrieved chunk identified by the curated current evidence list. We verify its scheme, version and verbatim quote. These references predate the analysis. This indicator misses valid alternate passages and inherits mistakes in the reference. Neither definition requires the generated answer to contain a citation.

For each condition, count the queries passing both checks, either alone or neither. Disagreement is the sum of the two single-check counts divided by all queries. This comparison was designed after observing the original results. We report descriptive counts and sensitivity analyses, with no new confirmatory hypothesis or independent-trial significance test. No model response, judge or human answer label enters these counts.

### 3. Results

![Retrieval overlap for three conditions](measurement.png)

**Figure 1.** Rows indicate a numerical match. Columns indicate retrieval of the benchmark's cited chunk. Orange cells count disagreements. Each panel contains the same 168 queries.

| Retrieval | Both | Number only | Reference only | Neither | Disagreement |
|---|---:|---:|---:|---:|---:|
| R1 unrestricted | 74 | 14 | 15 | 65 | 17.3% |
| R2 current version | 135 | 6 | 15 | 12 | 12.5% |
| R3 two versions | 77 | 18 | 18 | 55 | 21.4% |

Both R3 measures report coverage of 95/168 (56.5%). Their intersection comprises 77 of the 113 queries accepted by at least one check. Switching measures replaces 18 of the 95 accepted queries. Numeric matches cover 17 facts and reference hits cover 19. The underlying question set and retriever stay unchanged.

**Where the differences arise.** The 18 reference-only cases are six queries each for UHT milk, the single-account Monthly Income Scheme limit and the updated-return window. Their reference quotations use “Nil”, “nine lakh” and “four years”. The 18 number-only cases concern ice cream (8), almonds (1), the senior-interest threshold (4), and three KCC facts (5). The GST annexure places multiple 5% entries in one chunk while ice cream appears in the next. A separate KCC summary repeats the collateral waiver threshold outside the annotated chunk. This last case illustrates why a missing reference cannot be assumed to be a retrieval error. See the [per-fact counts](audit.md) with two answer slots per query and the [source inventory](../data/SOURCES.md).

**Sensitivity.** The rules disagree on 11/56 English, 12/56 Hindi and 13/56 Gujarati queries. These small differences do not establish a language effect. Collapsing duplicate ordered contexts within each fact leaves 28 disagreements among 128 distinct combinations (21.9%). Omitting one scheme at a time gives 15.6–25.0%. Omitting the two contested KCC facts gives 14 number-only and 18 reference-only cases among 156 queries. The [KCC review](../docs/kcc-adjudication.md) distinguishes credit sanctions from subsidy ceilings. We keep the frozen values for reproducibility and do not treat either disputed comparison as evidence that a model recalled an obsolete law.

**Coverage gaps.** All eight minimum-support-price facts lack reference hits at R1 depth four. At depth eight only three of these facts have any hit. The [supplement](measurement.md) reports each fact separately. An additional retrieval-only stress test removed date bounds for a deterministic quarter-share mask. Expired chunks appeared in 82 of 168 filtered contexts, versus zero with intact metadata. Inverting windows under the same mask yielded 94. These single-mask results depend on which chunks were selected. They do not estimate answer quality.

### 4. Consequences for downstream evaluation

This section uses archived automated labels and is secondary. The original numeric subset contains 13/190 answers labelled outdated. Using the source reference selects 8/190. The change from 6.8% to 4.2% arises solely from changing the subset. No generated answer changed. The two Gemini variants contribute paired observations and share a model family. Independent test-label validation remains pending. We make no claim of a true error rate, memorisation, checker superiority or human agreement. Readers interested only in retrieval can omit this section without affecting any preceding result.

The [frozen study](../docs/preregistration.md) addressed a different question. H1 missed its lower-bound criterion, and H2 was inconclusive under the paired fallback. The original answer-level H3 tests and subsequent fact-level sensitivity differ in their units of analysis. The [audit](../docs/publication-audit.md) preserves both. This measurement study cannot retrospectively rescue a preregistered hypothesis.

### 5. Limitations and conclusion

The sample is small, uneven across facts and drawn from a single policy corpus. Some releases restate earlier values. A ministry summary may conflict with later implementation evidence. These sources are not a comprehensive legal record. The reference check measures retrieval of known evidence, and the numeric check depends on a particular parser. Better word-number handling may reduce one source of disagreement. Neither resolves beneficiary, eligibility or effective-date scope. A full semantic evaluation would require independent readers to assess those qualifications, including cases where both checks agree.

A single percentage can conceal which examples an evaluation accepts. For quantitative policy RAG, report the cross-tabulation, deduplicate identical retrievals across answerers, identify facts with no coverage and show how conditional answer metrics depend on the inclusion rule.

### Reproducibility

From a synced checkout, run `uv run --no-sync python scripts/audit_results.py --final`. The command uses local embeddings, verifies recorded passage IDs and published tables, and regenerates the [measurement supplement](measurement.md), Figure 1 and [sensitivity analyses](audit.md). The [validation instructions](../docs/publication-audit.md) distinguish answer review from evidence review. All new analyses are exploratory. No tuning was performed on the held-out set.
