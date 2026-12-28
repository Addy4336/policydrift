"""Prepare blinded review and non-text replay metadata from private final logs."""

import argparse
import csv
import json
import random
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from policydrift.analysis.data import load_all, load_manifest
from policydrift.analysis.report import write_csv
from policydrift.bench.facts import load_facts
from policydrift.bench.split import load_items
from policydrift.experiments.prompts import format_passages
from policydrift.retrieval.search import load_chunks
from policydrift.scoring.agreement import export_label_sheet, export_pooled_label_sheet
from policydrift.scoring.matcher import score_answer
from policydrift.scoring.pipeline import ScoreRecord, describe_value, load_answers


def prepare(root: Path, out: Path) -> None:
    items = {i.item_id: i for i in load_items(Path.cwd(), "test", final=True)}
    _, dirs = load_manifest(Path("paper/runs.test.yaml"))
    runs = [root / d for d in dirs]
    rows = load_all(runs)
    with TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "answers.csv"
        write_csv(csv_path, rows)
        if csv_path.read_bytes() != Path("paper/test/tables/answers.csv").read_bytes():
            raise ValueError("Recovered outcomes differ from the published CSV")
    pool, index = [], {}
    for run in runs:
        lines = (run / "scores.jsonl").read_text(encoding="utf8").splitlines()
        for a, line in zip(load_answers(run), lines, strict=True):
            s = ScoreRecord.model_validate_json(line)
            index[(run.name, (s.model, s.item_id, s.language), s.condition)] = (s, a)
    metadata = []
    for r in rows:
        s, a = index.pop((r.run, r.key, r.condition))
        if (r.run, r.key, r.fact_id, r.condition, r.label) != (
            a["run_id"],
            (s.model, s.item_id, s.language),
            s.fact_id,
            s.condition,
            s.label,
        ):
            raise ValueError("Raw score order mismatch")
        item = items[s.item_id]
        verdict = score_answer(a["answer"], item.old.value, item.current.value)
        if (s.method == "matcher") != (verdict.label is not None) or (
            verdict.label and verdict.label != s.label
        ):
            raise ValueError("Frozen matcher mismatch")
        metadata.append([s.method, r.has_current, r.cached, r.latency_s, a["chunk_ids"]])
        if r.answered:
            pool.append((s, a))
    # Shuffle before deduplication so repeated strings do not privilege the first model.
    random.Random(20261228).shuffle(pool)
    unique = {}
    for s, a in pool:
        key = (items[s.item_id].questions[s.language], s.language, " ".join(a["answer"].split()))
        unique.setdefault(key, (s, a))
    out.mkdir(parents=True, exist_ok=False)
    scores, answers = zip(*unique.values(), strict=True)
    sheet = out / "review.csv"
    if any(a["answer"].lstrip().startswith(("=", "+", "-", "@")) for a in answers):
        raise ValueError("Unsafe leading spreadsheet character")
    if export_label_sheet(scores, answers, items, sheet, size=100, seed=20261228) != 100:
        raise ValueError("Incomplete sample")
    with sheet.open(encoding="utf-8-sig", newline="") as f:
        reviewed = {
            (r["question"], r["language"], " ".join(r["answer"].split())) for r in csv.DictReader(f)
        }
    # Enrichment is diagnostic only. Never include this sample in validation kappa.
    neg = re.compile("नहीं दिया|नहीं दी|આપવામાં આવ્યો નથી|આપેલો નથી|આપવામાં આવી નથી|આપેલ નથી")
    stale = {
        (s.model, s.item_id, s.language)
        for s, a in pool
        if s.condition == "R3"
        and a["mitigation"] == "none"
        and s.label == "outdated"
        and a["context_has_current"]
    }
    targets = {}
    hits = Counter()
    for s, a in pool:
        key = (items[s.item_id].questions[s.language], s.language, " ".join(a["answer"].split()))
        suspect = s.condition != "R0" and s.label == "other" and neg.search(a["answer"])
        if suspect:
            hits[a["mitigation"]] += 1
        paired = s.condition == "R3" and (s.model, s.item_id, s.language) in stale
        if (suspect or paired) and key not in reviewed:
            targets[key] = (a["run_id"], s, a)
    n = export_pooled_label_sheet(
        list(targets.values()), items, out / "diagnostic.csv", size=len(targets)
    )
    print("Possible refusals", hits, "additional diagnostic rows", n)
    (out / "metadata.jsonl").write_text(
        "".join(json.dumps(m, separators=(",", ":")) + "\n" for m in metadata),
        encoding="utf8",
        newline="\n",
    )
    chunks = {c.chunk_id: c for c in load_chunks(Path("data/processed/chunks.jsonl"))}
    contexts = sorted(
        {
            (r.fact_id, tuple(m[-1]))
            for r, m in zip(rows, metadata, strict=True)
            if r.condition == "R3" and r.mitigation == "none"
        }
    )
    random.Random(20261228).shuffle(contexts)
    facts = {i.fact_id: i for i in items.values()}
    with (out / "contexts.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["row_id", "attribute", "candidate_value", "passages", "support", "span", "note"]
        )
        for n, (fact, ids) in enumerate(contexts, 1):
            item = facts[fact]
            writer.writerow(
                [
                    n,
                    item.attribute,
                    describe_value(item.kind, item.current.value),
                    format_passages([chunks[i] for i in ids], True),
                    "",
                    "",
                    "",
                ]
            )
    (out / "contexts.key.json").write_text(json.dumps(contexts), encoding="utf8")
    gold = {
        f.id: {e.chunk_id for e in f.current.evidence} for f in load_facts(Path("data/facts.yaml"))
    }
    flags = {
        (r.fact_id, tuple(m[-1])): r.has_current
        for r, m in zip(rows, metadata, strict=True)
        if r.condition == "R3" and r.mitigation == "none"
    }
    short = []
    controls = {True: [], False: []}
    for k in contexts:
        fact, ids = k
        if flags[k] != bool(gold[fact].intersection(ids)):
            short.append(k)
        else:
            controls[flags[k]].append(k)
    for stratum in controls.values():
        short.extend(stratum[:4])
    with (
        (out / "contexts.csv").open(encoding="utf-8-sig", newline="") as full,
        (out / "pilot.csv").open("w", encoding="utf-8-sig", newline="") as pilot,
    ):
        reader = csv.reader(full)
        writer = csv.writer(pilot)
        writer.writerow(next(reader))
        for k, row in zip(contexts, reader, strict=True):
            if k in short:
                writer.writerow(row)
    print("Evidence pilot", len(short))
    print("Unique evidence contexts", len(contexts))
    print("Original scoring decisions", Counter(m[0] for m in metadata))
    print("Unique question/answer combinations", len(unique))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, default=Path(".cache/validation"))
    args = parser.parse_args()
    prepare(args.root, args.out)
