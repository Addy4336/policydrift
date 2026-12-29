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


def overlap(pairs):
    counts = Counter(pairs)
    both, numeric, cited, neither = [
        counts[key] for key in ((True, True), (True, False), (False, True), (False, False))
    ]
    total = counts.total()
    return [total, both, numeric, cited, neither, f"{100 * (numeric + cited) / total:.1f}%"]


def plot_overlap(groups):
    """The off-diagonal cells are the two directions of disagreement."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    fig, axes = plt.subplots(1, 3, figsize=(8, 3.3))
    for ax, (name, _, both, n, c, neither, rate), title in zip(
        axes, groups[:3], ["Unrestricted", "Current only", "Both versions"], strict=True
    ):
        ax.set(xlim=(0, 2), ylim=(2, 0), aspect="equal")
        ax.set_xticks([0.5, 1.5], ["Cited", "Uncited"])
        ax.set_yticks([0.5, 1.5], ["Match", "No match"] if ax is axes[0] else [])
        ax.tick_params(length=0, labelsize=9)
        ax.set_title(f"{name}   {title}", fontsize=10, weight="bold", pad=9)
        for i, value in enumerate((both, n, c, neither)):
            x, y = i % 2, i // 2
            color = "#f8d4a4" if x != y else "#e2eef2"
            ax.add_patch(Rectangle((x, y), 1, 1, fc=color, ec="white", lw=2))
            ax.text(
                x + 0.5, y + 0.5, str(value), ha="center", va="center", fontsize=16, color="#173443"
            )
        ax.set_xlabel(f"{rate} disagreement", fontsize=10, labelpad=8)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.subplots_adjust(left=0.115, right=0.99, bottom=0.23, top=0.88, wspace=0.16)
    fig.savefig("paper/measurement.png", dpi=300)
    plt.close(fig)


def measurement(ret, facts, contexts):
    """No model responses or scores enter the retrieval analysis."""
    from policydrift.retrieval.search import Filters

    cfg = load_config(Path("configs/final/test-baseline-gemini-flash-lite.yaml"))
    entries = {}
    for (arm, cond, (_, item, lang)), (_, fid, flag, cited, ids) in contexts.items():
        if arm != "none" or cond == "R0":
            continue
        key = (cond, item, lang)
        record = (fid, flag, cited, tuple(ids))
        if entries.setdefault(key, record) != record:
            raise ValueError(f"Retrieval differs between models for {key}")
    groups = []
    for cond in ("R1", "R2", "R3"):
        selected = [
            (fid, lang, n, c, ids)
            for (mode, _, lang), (fid, n, c, ids) in entries.items()
            if mode == cond
        ]
        if len(selected) != 168:
            raise ValueError("Expected 56 items in three languages per condition")
        groups.append([cond, *overlap((n, c) for _, _, n, c, _ in selected)])
        if cond != "R3":
            continue
        for lang in cfg.languages:
            groups.append(
                [lang, *overlap((n, c) for _, language, n, c, _ in selected if language == lang)]
            )
        groups.append(
            [
                "Without disputed pair",
                *overlap((n, c) for f, _, n, c, _ in selected if f not in DISPUTED),
            ]
        )
        unique = {(f, ids): (n, c) for f, _, n, c, ids in selected}
        groups.append(["Distinct fact + ordered context", *overlap(unique.values())])
        for scheme in sorted({facts[f].scheme for f, _, _, _, _ in selected}):
            groups.append(
                [
                    f"Without {scheme}",
                    *overlap((n, c) for f, _, n, c, _ in selected if facts[f].scheme != scheme),
                ]
            )

    recalls = {}
    stress = []
    items = select_items(cfg, Path.cwd(), True)
    for _, item, lang, cond, _ in plan(cfg, items):
        if cond != "R1":
            continue
        f = facts[item.fact_id]
        gold = {e.chunk_id for e in f.current.evidence}
        hits = ret.search(item.questions[lang], 8, Filters(language="en"))
        if tuple(h.chunk.chunk_id for h in hits[:4]) != entries[(cond, item.item_id, lang)][3]:
            raise ValueError("R1 ranking drift")
        counts = recalls.setdefault(f.id, Counter())
        counts["n"] += 1
        for k in (4, 8):
            counts[k] += any(h.chunk.chunk_id in gold for h in hits[:k])
    mc = load_config(Path("configs/final/test-m-c-gemini-flash-lite.yaml"))
    for mode, share in [
        ("none", 0),
        ("missing", 0.25),
        ("wrong", 0.25),
        ("missing", 1.0),
        ("wrong", 1.0),
    ]:
        variants = mc.model_copy(update={"date_corruption": mode, "date_corruption_share": share})
        expired = changed = 0
        for model, item, lang, cond, pos in plan(mc, items):
            original = contexts[("M-c", cond, (model, item.item_id, lang))][4]
            chunks = select_context(ret, item, lang, cond, variants, pos).chunks
            changed += [c.chunk_id for c in chunks] != original
            expired += any(c.effective_to and c.effective_to < mc.as_of for c in chunks)
        stress.append([mode, f"{share:.0%}", changed, expired])
    return groups, "\n".join(
        [
            "# Retrieval measurement supplement",
            "",
            "Post hoc unless specified. No answer text, labels or judge calls are used.",
            "Numeric means a parsed number equals the current target anywhere. Cited means a "
            "retrieved chunk carries the benchmark's exact source reference. Neither establishes "
            "semantic sufficiency. Each query counts once across answerers. Subsets below R3 "
            "are R3 only. Repeated facts and sources make these descriptive counts.",
            "",
            md_table(
                [
                    "Set",
                    "Queries or contexts",
                    "Both",
                    "Numeric only",
                    "Cited only",
                    "Neither",
                    "Disagree",
                ],
                groups,
            ),
            "## R1 cited-chunk recall by fact",
            "",
            "Prespecified descriptive depths. Entries count queries retrieving at least one "
            "curated current reference among the first k English passages. No answers at k=8.",
            "",
            md_table(
                ["Fact", "Queries", "Hits at 4", "Hits at 8"],
                [[f, c["n"], c[4], c[8]] for f, c in sorted(recalls.items())],
            ),
            "## Date corruption in version-filtered R1",
            "",
            "Retrieval only, 168 queries per scenario. Exploratory mask shares, seed 20261101. "
            "The same chunk mask applies across queries. Missing removes both bounds. Wrong "
            "reopens closed windows and closes open ones. Expired means at least one returned "
            "chunk originally ended before 1 November 2026. Changed compares ordered IDs to "
            "intact filtering. This does not estimate the effect on generated answers.",
            "",
            md_table(["Mask", "Target share", "Changed", "Contains expired"], stress),
        ]
    )


def offline_inputs(tmp):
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
    return ret, facts


def replay(tmp):
    ret, facts = offline_inputs(tmp)
    by_id = {c.chunk_id: c for c in ret.chunks}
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
    supplement = measurement(ret, facts, contexts)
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
    return rows, evidence, supplement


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
        rows, evidence, (groups, supplement) = replay(Path(folder))
        rebuilt = Path(folder) / "rebuilt"
        build_paper(rows, rebuilt, "PolicyDrift results (test split)")
        for path in [rebuilt / "results.md", *(rebuilt / "tables").glob("*")]:
            if path.read_bytes() != (TABLES.parent / path.relative_to(rebuilt)).read_bytes():
                raise ValueError(f"Published file differs: {path.name}")
        output = report(rows, evidence)
    Path("paper/audit.md").write_text(output, encoding="utf-8", newline="\n")
    plot_overlap(groups)
    Path("paper/measurement.md").write_text(supplement, encoding="utf-8", newline="\n")
