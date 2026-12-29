# Publication decision after independent audit

**Decision on 28 December 2026** — Draft a measurement and benchmark paper. Hold claims of checker superiority, deployment safety, causal memorisation and cross-family generalisation. No prompts, retrieval settings, hypotheses, scoring rules, gold values or published estimates changed in this review.

Suggested title — *When a Number Matches the Wrong Rule: Auditing Evidence in Multilingual Policy RAG*.

## Follow-up

The [new controls](../paper/evidence_checks.md) extend the original audit below.
Parsing English number words and Nil changes R3 disagreement from 36 to 18
of 168 queries. There are 128 distinct ordered and 88 unordered fact-context
combinations. After removing all three KCC comparisons, the 13 remaining
number-only cases contributed 26 automatic refusals and no extra stale labels.
The new date-mask study covers retrieval only. For passage review use the
[blinded protocol](judgments.md) separately from answer-label calibration.

## What we can defend

We recovered the ten [manifest](../paper/runs.test.yaml) runs from the exact GitHub Actions cache for [52130060320](https://github.com/Addy4336/policydrift/actions/runs/52130060320). The original scored logs reproduce all 2,688 exported slots, eight Markdown tables and the combined report byte for byte, including timing. The independent script supplied by the author reproduced the same tables except timing using only the earlier public export and seeds. These are replays of one experiment. No new inference or independent model replication occurred.

- **H1** missed the frozen lower-bound criterion even before multiplicity adjustment. R3 had 13/190 stale answers with a fact-bootstrap interval of 1.9–13.3%. R2 had 3/282. The report prints nominal intervals. Do not describe those intervals as Holm-adjusted. All 13 stale R3 cases also had a stale R0 response. That association alone cannot identify memorisation.
- **H2** remains inconclusive. The [paired fallback](../paper/test/tables/h2.md) uses all R2 and R3 answers. The audit's 8/64, 4/64 and 1/62 are a narrower exploratory subset. Neither analysis establishes language equivalence. Both answerers are Gemini variants and all retrieved evidence is English.
- **H3** met the original answer-level criterion for M-a1 and M-b against baseline. Retain those [preregistered results](../paper/test/tables/h3_r3.md) and disclose dependencies. Each intervention improved five facts on net and worsened none under the numeric flag. The exploratory fact sign tests give Holm p = 0.0938 for each. Ties contribute no sign. This test has little power and facts can also share a scheme. It addresses direction across facts, a different question from the change across answers.
- **What the checker changed** — Among the 13 stale baseline answers passing the numeric test, M-a1 and M-b each produced seven current answers. M-b also produced three refusals. Across all matched outcomes M-b gained six current answers net at 2.2× baseline tokens. The direct paired checker versus prompt comparison has p = 0.453 in the restricted set. This was exploratory and establishes neither superiority nor equivalence. Where the numeric flag failed, zero of 26 stale answers became current with any of the three interventions.

## What changes when we measure evidence differently

See the [post-hoc tables and transitions](../paper/audit.md). The frozen test detects the number anywhere. The independent script uses custom expressions for 12 facts and falls back to the numeric flag elsewhere. Its chocolate expression can also match the ice cream row ending in “containing cocoa”. Its 196 positives are a useful sensitivity analysis with no independent semantic adjudication.

The second sensitivity check uses each of the 28 facts' existing current evidence references. It requires the retrieved chunk ID, correct scheme and version, and the verbatim quote in that chunk. Of 336 baseline R3 slots, each rule selects 190, but only 154 overlap. **36 enter and 36 leave**. The counts include two models receiving identical evidence. Numeric matching can accept a neighbouring GST row or miss Nil and spelled-out amounts. The cited-chunk rule can miss valid paraphrases in another passage. Neither is semantic ground truth.

The cited set spans 19 facts with 8/190 stale, compared with 17 facts and 13/190 under numeric matching. Eight MSP facts have zero cited coverage. Audit the retrieved rows and alternative passages independently, blinded to answer, arm and score. Record supports / insufficient / conflicting and a supporting span. Include the 72 discordant slots and a control sample from both agreement groups. The blinded contexts.csv covers all 128 distinct combinations of fact and ordered passage IDs. Use its support, span and note columns. Row IDs map to the separate key starting at 1.

## Two disputed gold labels

**Update following [source adjudication](kcc-adjudication.md).** The August 2026 ministry answer supports ₹3 lakh for crop benefits and ₹2 lakh for allied-only benefits. The latter does not establish a general loan sanction limit. Withhold both facts from claims about verified changes. The November effective instrument remains unconfirmed. The [measurement supplement](../paper/measurement.md) now includes both the exclusion and retrieval-only date stress tests.

[RBI/2025-26/193, clause (iii)](https://rbi.org.in/Scripts/NotificationUser.aspx?Id=13270) specifies ₹3 lakh overall and ₹2 lakh for allied-only borrowers for FY 2025–26. The [PIB backgrounder](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2238004&lang=2) reports increases to ₹5 lakh while separately discussing concessional rates up to ₹3 lakh. A credit limit and an interest benefit ceiling can differ. The RBI circular alone does not resolve the 1 November 2026 study date.

Keep the frozen labels. Report the paired exclusions of kcc-short-term-loan-limit and kcc-fisheries-allied-limit separately. The checker goes from 8 to 3 stale across 177 pairs with a change interval reaching zero. Before asserting either amount as legally applicable, obtain the FY 2026–27 implementation instrument and document its borrower scope and effective date. The collateral-free limit is a separate fact.

## Validation before submission

1. Use the blinded 100-row review sheet first. It contains 34 English, 33 Hindi and 33 Gujarati rows, 67 judge and 33 matcher decisions from 2,147 unique question-language-answer combinations. Sampling favours judge decisions. Report agreement by method and the enriched sampling design. Do not infer population accuracy from the pooled sample.
2. Give only the CSV to independent proficient readers. Leave the key hidden. Keep row IDs and answer text intact. Enter current or outdated for the applicable value the answer commits to, ignoring historical mentions. Use refusal for an explicit inability to answer or missing evidence. Use other for a different value or genuinely ambiguous commitment. Put reasoning errors and source disputes in note. Preserve the original CSV name beside its key for scoring. Do not count AI-generated labels as independent human review.
3. Review diagnostic.csv separately. The supplied phrase screen flags 75 possible refusals among retrieved answers labelled other, including 28 baseline cases. The diagnostic sheet adds the primary stale cases and paired outputs, then removes duplicates and validation overlap. It contains 111 rows. Do not pool it with validation. Report adjudicated sensitivity separately. Reassigning other to refusal alone leaves the stale denominator unchanged.
4. Of 2,688 records, 2,176 matcher decisions replay exactly, 511 were judge-decided and one unresolved. Only seven judge labels are outdated. Check rare positives explicitly. Follow the frozen κ threshold and human fallback. Verify who produced the earlier dev labels before describing them as human.
5. For a stronger mitigation claim, preregister fresh schemes and independent facts, a second model family, manually verified evidence and direct checker versus date-only comparison. Plan sample size on discordant facts. Keep this test split closed to tuning. Report incomplete preregistered analyses, including the missing/wrong-date stress test unless supported by a separate run.

## Reproduction

Run from the repository root. The first command uses committed data offline. The second requires the private manifest directories under runs/ and a fresh output directory. Neither invokes a model.

~~~sh
uv run --no-sync python scripts/audit_results.py --final
uv run --no-sync python scripts/prepare_review.py --final --out .cache/review
uv run --no-sync policydrift label-agree .cache/review/review.csv
~~~

Run the last command after all 100 rows are labelled. The [metadata](../paper/audit_metadata.jsonl) arrays follow the SHA-256-pinned published CSV order, one per row, with method, recorded numeric flag, cache hit, latency seconds and ordered chunk IDs. No raw replies or credentials are included. Original timing counts uncached work and cannot estimate end-to-end latency on a fresh call sequence.

Git normalized 134 CRLF endings in the original facts.yaml. The original local hash matches FROZEN.json and its LF-normalized bytes match the committed version at the freeze commit. The replay accepts those two exact digests only. Frozen files remain unchanged.
