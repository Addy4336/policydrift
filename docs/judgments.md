# Import human evidence judgments

From a synced checkout, generate the blinded materials offline. Choose a new
private directory. The exporter refuses to overwrite existing work.

~~~sh
uv run --no-sync python scripts/evidence_checks.py --final --review .cache/readers
~~~

Give each reader a separate copy of reader.csv. Keep key.csv private until
both finish. Preserve IDs and headers when saving UTF-8 CSV. The sheet has
146 core and 20 audit fact-passage pairs. Core includes retrieved R3 pairs
with a target-version passage or a words match. Audit samples 20 unmatched
non-target pairs from all three retrieval conditions. This is a selected
sample. Unreviewed passages cannot be treated as negatives.

~~~sh
uv run --no-sync python scripts/score_judgments.py --key .cache/readers/key.csv --reader-a .cache/readers/a.csv --reader-b .cache/readers/b.csv --adjudicated .cache/readers/final.csv
~~~

Omit `--adjudicated` for independent agreement alone. Omit both reader options
to inspect adjudication alone. The key alone or entirely blank templates
produce a successful JSON report with unavailable results marked
`"not available"`. The command writes only to stdout. Invalid inputs exit
with code 2 and a diagnostic on stderr.

## Validation and support

- Complete mode expects each key ID exactly once per sheet and an answer
  for every row once labeling starts. Order is immaterial. Add `--partial`
  to allow absent rows and blank answers. Unknown or duplicate IDs, malformed
  records and invalid values still fail. The key defines the full population.
- Enter `yes`, `no` or `unsure`. For `yes`, supply `value_stated` as a
  nonnegative decimal in the requested unit, without commas, symbols or
  unit suffixes. A supplied value is always validated. Support requires
  `yes` and exact numeric equality with `benchmark_current_value`.
  A different value or `no` is negative. An unsure answer remains unresolved.
- Optional status accepts `in force`, `proposed`, `earlier value` or `unclear`.
  Record supporting words and notes for review. Status does not determine
  value support. This assessment cannot establish legal force.

## Reading the report

Agreement uses only paired, decisive judgments before adjudication. For
both-support count A, both-negative count D and total disagreements X,
raw agreement is (A + D) / n, positive agreement is 2A / (2A + X), and
negative agreement is 2D / (2D + X). Cohen's kappa corrects raw agreement
for chance using the two readers' marginal rates. Undefined ratios are
JSON `null`, including kappa when chance agreement is one.

A separate human-adjudicated copy of the same sheet supplies all final
labels. No reader decisions are carried forward automatically. Each tier
reports missing, unsure, decisive and supporting counts. On decisive rows
only, the report compares the original numeric check (digits), numeric
check with words (words) and curated reference against support. Precision
is TP / (TP + FP) and recall is TP / (TP + FN). These are post hoc,
exploratory descriptions of sampled passages. Keep audit and core separate.
Partial results may reflect which examples were reviewed first.
