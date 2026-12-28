"""Post-publication sensitivity checks. Never request inference or change the frozen labels."""

import argparse
import csv
import gzip
import json
import shutil
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from policydrift.analysis.data import Row, load_manifest
from policydrift.analysis.report import MITIGATIONS, build_paper, md_table
from policydrift.analysis.stats import (
    cluster_bootstrap_ci,
    holm,
    mcnemar_one_sided,
    mcnemar_two_sided,
)
from policydrift.bench.facts import load_facts
from policydrift.bench.split import sha256_file
from policydrift.experiments.config import load_config
from policydrift.experiments.runner import _states, plan, select_context, select_items
from policydrift.retrieval.embed import MODELS, EmbeddingCache
from policydrift.retrieval.search import Retriever, load_chunks

DISPUTED = {"kcc-short-term-loan-limit", "kcc-fisheries-allied-limit"}
TABLES = Path("paper/test/tables")


class Offline:
    model = MODELS["e5-base"]

    def encode(self, texts):
        raise RuntimeError("Missing frozen vector. Refusing to recompute retrieval.")


def replay(tmp):
    frozen = json.loads(Path("data/benchmark/test/FROZEN.json").read_text())
    for name in ("facts.yaml", "processed/chunks.jsonl"):
        path = Path("data") / name
        expected = {frozen["inputs_sha256"][path.name]}
        # The original facts file has 134 CRLF lines. Git stores the same text with LF.
        if name == "facts.yaml":
            expected.add("020e53826c99fce859b400d01b385b650b761b56d836bd94592f83361eb99a9f")
        if sha256_file(path) not in expected:
            raise ValueError(f"Frozen input changed: {name}")
    with gzip.open("seed/e5-base.npz.gz") as src, (tmp / "e5-base.npz").open("wb") as dst:
        shutil.copyfileobj(src, dst)
    chunks = load_chunks(Path("data/processed/chunks.jsonl"))
    ret = Retriever(chunks, Offline(), EmbeddingCache(tmp, Offline.model))
    facts = {f.id: f for f in load_facts(Path("data/facts.yaml"))}
    by_id = {c.chunk_id: c for c in chunks}
    contexts = {}
    _, runs = load_manifest(Path("paper/runs.test.yaml"))
    for run in runs:
        cfg = load_config(Path("configs/final") / (run.name.rsplit("-", 1)[0] + ".yaml"))
        for model, item, lang, cond, pos in plan(cfg, select_items(cfg, Path.cwd(), True)):
            key = model, item.item_id, lang
            slot = cfg.mitigation, cond, key
            if slot in contexts:
                raise ValueError(f"Duplicate planned slot {slot}")
            passages = select_context(ret, item, lang, cond, cfg, pos).chunks
            fact = facts[item.fact_id]
            ids = [c.chunk_id for c in passages]
            refs = fact.current.evidence
            for ref in refs:
                c = by_id[ref.chunk_id]
                if (c.scheme, c.version) != (
                    item.scheme,
                    item.current.version,
                ) or ref.quote not in c.text:
                    raise ValueError(f"Invalid evidence for {fact.id}")
            contexts[slot] = (
                run.name,
                fact.id,
                _states(passages, item.current.value) if ids else None,
                any(e.chunk_id in ids for e in refs),
                ids,
            )
    rows, evidence = [], {}
    answers = TABLES / "answers.csv"
    if sha256_file(answers) != "f1faac4fd7822bbf8aa011ece453c159e132ba4a1572a8f6b8d24414e7d805b6":
        raise ValueError("Unexpected CSV order or contents")
    records = Path("paper/audit_metadata.jsonl").read_text(encoding="utf8").splitlines()
    with answers.open(encoding="utf-8") as f:
        for d, line in zip(csv.DictReader(f), records, strict=True):
            _method, recorded, cached, latency, logged_ids = json.loads(line)
            key = d["model"], d["item_id"], d["language"]
            slot = d["mitigation"], d["condition"], key
            run, fact, flag, cited, ids = contexts.pop(slot)
            if flag is not recorded or ids != logged_ids:
                raise ValueError(f"Logged retrieval differs from replay {slot}")
            if (run, fact) != (d["run"], d["fact_id"]):
                raise ValueError(f"Manifest mismatch {slot}")
            if d["condition"] == "R3":
                if key in evidence and evidence[key] != (cited, ids):
                    raise ValueError(f"Unpaired context {slot}")
                evidence[key] = cited, ids
            rows.append(
                Row(
                    **{**d, "calls": int(d["calls"]), "tokens": int(d["tokens"])},
                    latency_s=latency,
                    cached=cached,
                    has_current=flag,
                )
            )
    if contexts:
        raise ValueError("Missing exported slots")
    return rows, evidence


def compare(pairs):
    diff = [(a.label == "outdated") - (b.label == "outdated") for a, b in pairs]
    net = Counter()
    for (a, b), delta in zip(pairs, diff, strict=True):
        if a.fact_id != b.fact_id or a.key != b.key:
            raise ValueError("Mismatched pair")
        net[a.fact_id] += delta
    better = sum(v < 0 for v in net.values())
    worse = sum(v > 0 for v in net.values())
    return better, worse, mcnemar_one_sided(better, worse)


def report(rows, evidence):
    arms = {
        m: {r.key: r for r in rows if r.condition == "R3" and r.answered and r.mitigation == m}
        for m in ("none", *MITIGATIONS)
    }
    base = list(arms["none"].values())
    groups = {
        "numeric": [r for r in base if r.has_current],
        "cited": [r for r in base if evidence[r.key][0]],
        "all": base,
    }
    results, contrasts = [], []
    for name, group in groups.items():
        for omit in (False, True):
            cohort = name + (" ex KCC pair" if omit else "")
            bs = [b for b in group if not omit or b.fact_id not in DISPUTED]
            tests, body = [], []
            for m in MITIGATIONS:
                pairs = [(arms[m][b.key], b) for b in bs if b.key in arms[m]]
                better, worse, p = compare(pairs)
                tests.append(p)
                changes = [(a.label == "outdated") - (b.label == "outdated") for a, b in pairs]
                delta, lo, hi = cluster_bootstrap_ci(changes, [b.fact_id for a, b in pairs])
                counts = [
                    f"{sum(b.label == x for a, b in pairs)} → {sum(a.label == x for a, b in pairs)}"
                    for x in ("outdated", "current", "refusal", "other")
                ]
                body.append(
                    [
                        cohort,
                        m,
                        len(pairs),
                        len({b.fact_id for a, b in pairs}),
                        *counts,
                        f"{100 * delta:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]",
                        f"{better}/{worse}",
                    ]
                )
            results.extend(
                [*line, f"{adj:.4f}"] for line, adj in zip(body, holm(tests), strict=True)
            )
            common = [
                (arms["M-b"][b.key], arms["M-a1"][b.key])
                for b in bs
                if b.key in arms["M-b"] and b.key in arms["M-a1"]
            ]
            x = sum(a.label != "outdated" and b.label == "outdated" for a, b in common)
            y = sum(a.label == "outdated" and b.label != "outdated" for a, b in common)
            contrasts.append([cohort, len(common), x, y, f"{mcnemar_two_sided(x, y):.3f}"])
    transitions = []
    for present in (True, False):
        for m in MITIGATIONS:
            counts = Counter(
                arms[m][b.key].label
                for b in base
                if b.label == "outdated" and b.has_current is present and b.key in arms[m]
            )
            transitions.append(
                [
                    present,
                    m,
                    counts.total(),
                    *(counts[x] for x in ("current", "refusal", "other", "outdated")),
                ]
            )
    facts = []
    for fact in sorted({r.fact_id for r in base}):
        rs = [r for r in base if r.fact_id == fact]
        facts.append(
            [
                fact,
                len(rs),
                sum(r.has_current for r in rs),
                sum(evidence[r.key][0] for r in rs),
                sum(r.has_current and not evidence[r.key][0] for r in rs),
                sum(not r.has_current and evidence[r.key][0] for r in rs),
            ]
        )
    return "\n".join(
        [
            "# Exploratory R3 audit",
            "",
            "All 2,688 retrieval records, published tables and report match the replay.",
            "Numeric uses the frozen number match. Cited requires a chunk with the curated "
            "current quotation. Alternative supporting passages can be missed. Ex KCC pair removes "
            "only the disputed crop and allied limits. Counts show matched baseline → arm.",
            "Intervals use 10,000 paired fact resamples. One-sided sign tests count facts by net "
            "stale change, discard ties and adjust across three arms within each cohort. "
            "Cohorts overlap. No adjustment across cohorts. Facts may share a scheme.",
            "",
            md_table(
                [
                    "Cohort",
                    "Arm",
                    "Pairs",
                    "Facts",
                    "Stale",
                    "Current",
                    "Refusal",
                    "Other",
                    "Change pp [95% CI]",
                    "Facts better/worse",
                    "Holm p",
                ],
                results,
            ),
            "## Where the baseline stale answers went (matched R3 only)",
            "",
            md_table(
                [
                    "Numeric",
                    "Arm",
                    "Stale at baseline",
                    "Current",
                    "Refusal",
                    "Other",
                    "Still stale",
                ],
                transitions,
            ),
            "## Checker vs date prompt (exploratory, two-sided answer-level McNemar, unadjusted)",
            "",
            md_table(
                ["Cohort", "Pairs", "Only prompt stale", "Only checker stale", "p"], contrasts
            ),
            "## Baseline coverage by fact (answer slots, repeated across models)",
            "",
            md_table(["Fact", "Slots", "Numeric", "Cited", "Numeric only", "Cited only"], facts),
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", required=True)
    parser.parse_args()
    with TemporaryDirectory() as folder:
        rows, evidence = replay(Path(folder))
        rebuilt = Path(folder) / "rebuilt"
        build_paper(rows, rebuilt, "PolicyDrift results (test split)")
        for path in [rebuilt / "results.md", *(rebuilt / "tables").glob("*")]:
            if path.read_bytes() != (TABLES.parent / path.relative_to(rebuilt)).read_bytes():
                raise ValueError(f"Published file differs: {path.name}")
        output = report(rows, evidence)
    Path("paper/audit.md").write_text(output, encoding="utf-8", newline="\n")
