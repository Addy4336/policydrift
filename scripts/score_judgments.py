"""Import blinded evidence judgments and print a descriptive JSON report."""

import argparse
import csv
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any

ANSWER = "states_a_value_for_this_rule (yes/no/unsure)"
STATUS = "status_in_passage (in force/proposed/earlier value/unclear)"
VALUE = "benchmark_current_value"
CHECKS = {
    "digits": "numeric_match_original",
    "words": "numeric_match_with_words",
    "reference": "curated_reference",
}
SHEET = {ANSWER, STATUS, "value_stated"}
KEY = {"tier", "split", "fact_id", "chunk_id", VALUE, "target_version", *CHECKS.values()}
type Rows = dict[str, dict[str, str]]
type Labels = dict[str, bool | None]


def read_rows(path: Path, required: set[str]) -> Rows:
    rows: Rows = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        missing = (required | {"row_id"}) - set(fields)
        if missing or len(fields) != len(set(fields)):
            raise ValueError(f"{path}: duplicate headers or missing columns {sorted(missing)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}: wrong field count near line {reader.line_num}")
            row_id = row["row_id"].strip()
            if not row_id or row_id in rows:
                raise ValueError(f"{path}: empty or duplicate row_id {row_id!r}")
            rows[row_id] = {k: v.strip() for k, v in row.items()}
    return rows


def number(value: str, where: str) -> Decimal:
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{where}: expected a nonnegative decimal, got {value!r}")
    return Decimal(value)


def read_key(path: Path) -> Rows:
    key = read_rows(path, KEY)
    if not key:
        raise ValueError("empty key")
    pairs = set()
    for i, row in key.items():
        where = f"{path} row {i}"
        pair = row["fact_id"], row["chunk_id"]
        if not all(pair) or pair in pairs:
            raise ValueError(f"{where}: missing or duplicate fact/chunk pair")
        pairs.add(pair)
        if row["tier"] not in {"core", "audit"} or row["split"] not in {"dev", "test"}:
            raise ValueError(f"{where}: invalid tier or split")
        for field in ("target_version", *CHECKS.values()):
            if row[field] not in {"0", "1"}:
                raise ValueError(f"{where}: invalid {field}")
        number(row[VALUE], where)
    return key


def read_labels(path: Path, key: Rows, partial: bool) -> Labels:
    rows = read_rows(path, SHEET)
    unknown = rows.keys() - key.keys()
    if unknown:
        raise ValueError(f"{path}: unknown row_id {sorted(unknown)}")
    labels: Labels = {}
    for i, row in rows.items():
        where = f"{path} row {i}"
        answer, status = row[ANSWER].lower(), row[STATUS].lower()
        if status not in {"", "in force", "proposed", "earlier value", "unclear"}:
            raise ValueError(f"{where}: invalid status {status!r}")
        value = row["value_stated"]
        if not answer:
            if value or status or row.get("supporting_words"):
                raise ValueError(f"{where}: missing answer")
            continue
        if answer not in {"yes", "no", "unsure"}:
            raise ValueError(f"{where}: invalid answer {answer!r}")
        stated = number(value, where) if value or answer == "yes" else None
        if answer == "unsure":
            labels[i] = None
        else:
            labels[i] = answer == "yes" and stated == Decimal(key[i][VALUE])
    if not partial and (len(rows) != len(key) or (labels and len(labels) != len(key))):
        raise ValueError(f"{path}: missing rows or answers (use --partial for unfinished sheets)")
    return labels


def ratio(a: int, b: int) -> float | None:
    return a / b if b else None


def agreement(a: Labels, b: Labels) -> dict[str, Any]:
    cells = Counter((a[i], b[i]) for i in a.keys() & b.keys())
    yes, no = cells[True, True], cells[False, False]
    ab, ba = cells[True, False], cells[False, True]
    n = yes + no + ab + ba
    expected = (yes + ab) * (yes + ba) + (no + ab) * (no + ba)
    return {
        "paired": cells.total(),
        "excluded_unsure": cells.total() - n,
        "n": n,
        "both_support": yes,
        "both_negative": no,
        "a_only": ab,
        "b_only": ba,
        "raw": ratio(yes + no, n),
        "positive": ratio(2 * yes, 2 * yes + ab + ba),
        "negative": ratio(2 * no, 2 * no + ab + ba),
        "cohen_kappa": ratio(n * (yes + no) - expected, n * n - expected),
    }


def describe(key: Rows, labels: Labels) -> dict[str, Any]:
    result = {}
    for tier in sorted({row["tier"] for row in key.values()}):
        ids = {i for i, row in key.items() if row["tier"] == tier}
        decided = {i for i in ids if labels.get(i) is not None}
        support = {i for i in decided if labels[i]}
        checks = {}
        for name, field in CHECKS.items():
            hits = {i for i in decided if key[i][field] == "1"}
            tp = len(hits & support)
            checks[name] = {
                "tp": tp,
                "fp": len(hits) - tp,
                "fn": len(support) - tp,
                "tn": len(decided - hits - support),
                "precision": ratio(tp, len(hits)),
                "recall": ratio(tp, len(support)),
            }
        result[tier] = {
            "total": len(ids),
            "missing": len(ids - labels.keys()),
            "unsure": len(ids & labels.keys()) - len(decided),
            "n": len(decided),
            "support": len(support),
            "support_rate": ratio(len(support), len(decided)),
            "checks": checks,
        }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--reader-a", type=Path)
    parser.add_argument("--reader-b", type=Path)
    parser.add_argument("--adjudicated", type=Path)
    parser.add_argument("--partial", action="store_true", help="allow missing rows and answers")
    args = parser.parse_args()
    if bool(args.reader_a) != bool(args.reader_b):
        parser.error("supply both --reader-a and --reader-b")
    try:
        key = read_key(args.key)
        if args.reader_a and args.reader_a.samefile(args.reader_b):
            parser.error("use separate reader files")
        a = read_labels(args.reader_a, key, args.partial) if args.reader_a else {}
        b = read_labels(args.reader_b, key, args.partial) if args.reader_b else {}
        final = read_labels(args.adjudicated, key, args.partial) if args.adjudicated else {}
        if not args.partial and bool(a) != bool(b):
            parser.error("one reader sheet is blank (use --partial)")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    report = {
        "analysis": "post hoc, exploratory",
        "partial": args.partial,
        "total": len(key),
        "reader_a_answers": len(a),
        "reader_b_answers": len(b),
        "agreement": agreement(a, b) if a or b else "not available",
        "adjudicated_by_tier": describe(key, final) if final else "not available",
    }
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
