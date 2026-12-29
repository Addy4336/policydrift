"""Exploratory retrieval measures. No inference and no changes to the frozen scorer."""

import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

import numpy as np

from policydrift.analysis.report import md_table
from policydrift.bench.split import load_items
from policydrift.experiments.config import load_config
from policydrift.experiments.runner import (
    _states,
    corrupted_dates,
    plan,
    select_context,
    select_items,
)
from policydrift.retrieval.search import Filters
from policydrift.scoring.matcher import same_value
from policydrift.scoring.numbers import _NUMBER, extract_numbers, strip_non_quantities

SMALL = dict(
    enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
        ]
    )
)
VALUES = {w: i for i, w in SMALL.items()}
VALUES.update(
    {
        w: 10 * i
        for i, w in enumerate(
            ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"], 2
        )
    }
)
VALUES["nil"] = 0
SCALE = {
    "hundred": 100,
    "thousand": 1000,
    "lakh": 100000,
    "lakhs": 100000,
    "crore": 10000000,
    "crores": 10000000,
}
WORD = re.compile(r"\b(?:" + "|".join([*VALUES, *SCALE]) + r")\b", re.I)
CUES = {
    "percent": r"(%|per\s?cent)",
    "years": r"-?\s*years?\b",
    "days": r"-?\s*days?\b",
    "months": r"-?\s*months?\b",
    "inr": r"(lakhs?|crores?|thousand|rupees|/-)",
}
STOP = set(
    [
        "the",
        "of",
        "for",
        "a",
        "an",
        "and",
        "or",
        "in",
        "to",
        "per",
        "on",
        "that",
        "under",
        "with",
        "at",
        "from",
        "is",
        "as",
        "by",
        "its",
        "rupees",
        "maximum",
        "minimum",
        "amount",
        "total",
        "value",
        "rate",
        "limit",
        "scheme",
        "new",
        "old",
        "current",
    ]
)


def words(text):
    """English cardinals with descending Indian scales. Do not sum lists."""
    tokens = list(WORD.finditer(text))
    i = 0
    while i < len(tokens):
        first = tokens[i]
        w = first.group().lower()
        i += 1
        if w not in VALUES:
            continue
        total = 0
        cur = VALUES[w]
        limit = float("inf")
        while i < len(tokens):
            gap = text[tokens[i - 1].end() : tokens[i].start()].lower()
            w = tokens[i].group().lower()
            if not re.fullmatch(r"[ -]+|\s+and\s+", gap):
                break
            if w in SCALE and SCALE[w] < limit and cur is not None and "and" not in gap:
                scale = SCALE[w]
                if scale == 100:
                    if cur >= 10:
                        break
                    cur *= 100
                else:
                    total += cur * scale
                    cur = None
                    limit = scale
            elif w in VALUES:
                n = VALUES[w]
                if cur is None:
                    if (
                        "and" in gap
                        and i + 1 < len(tokens)
                        and tokens[i + 1].group().lower() in SCALE
                    ):
                        break
                    cur = n
                elif (cur >= 100 and cur % 100 == 0) or (
                    cur % 100 >= 20 and cur % 10 == 0 and 0 < n < 10 and "and" not in gap
                ):
                    cur += n
                else:
                    break
            else:
                break
            i += 1
        yield first.start(), tokens[i - 1].end(), total + (cur or 0)


@cache
def spans(text):
    t = strip_non_quantities(text)
    digits = [(m.start(), m.end(), extract_numbers(m.group())[0]) for m in _NUMBER.finditer(t)]
    return t, digits, list(words(t))


def check(text, fact, terms):
    t, d, w = spans(text)
    value = fact.current.value
    digit = word = unit = entity = False
    for source, seq in enumerate((d, w)):
        for a, b, n in seq:
            if not same_value(n, value):
                continue
            digit |= source == 0
            word = True
            cue = re.match(CUES.get(fact.kind, ""), t[b:].lstrip(), re.I)
            money = fact.kind == "inr" and (
                re.search(r"(₹|Rs\.?|INR|rupees)\s*$", t[:a], re.I)
                or re.search("lakh|crore|thousand", t[a:b], re.I)
            )
            if cue or money or (source and n == 0):
                unit = True
                entity |= any(
                    re.search(r"\b" + e, t[max(0, a - 200) : b + 60].lower()) is not None
                    for e in terms
                )
    return digit, word, unit, entity


def resample(rows, *, coverage=False):
    counts = defaultdict(Counter)
    for cluster, x, y in rows:
        counts[cluster]["hits"] += int(x) - int(y) if coverage else int(x != y)
        counts[cluster]["n"] += 1
    arr = np.array([(c["hits"], c["n"]) for c in counts.values()])
    rng = np.random.default_rng(20261229)
    hits, n = arr[rng.integers(len(arr), size=(10000, len(arr)))].sum(1).T
    return 100 * hits / n


def interval(rows):
    return np.percentile(resample(rows), [2.5, 97.5])


def collision_rates(collisions, kind):
    return sorted(
        100 * w / n
        for _, k, n, _, w in collisions
        if (k if k in ("inr", "percent") else "counts") == kind
    )


def table(rows):
    cnt = Counter((x, y) for _, x, y in rows)
    return [cnt[k] for k in [(True, True), (True, False), (False, True), (False, False)]]


def masks(ret, en):
    cfg = load_config(Path("configs/final/test-m-c-gemini-flash-lite.yaml"))
    order = [
        [h.chunk for h in ret.search(i.questions[lang], len(en), Filters(language="en"))]
        for _, i, lang, _, _ in plan(cfg, select_items(cfg, Path.cwd(), True))
    ]

    def run(mode, seed):
        override = corrupted_dates(
            en,
            cfg.model_copy(
                update=dict(seed=seed, date_corruption=mode, date_corruption_share=0.25)
            ),
        )
        count = 0
        for ranked in order:
            selected = 0
            for c in ranked:
                start, end = override.get(c.chunk_id, (c.effective_from, c.effective_to))
                if (start and start > cfg.as_of) or (end and end < cfg.as_of):
                    continue
                if c.effective_to and c.effective_to < cfg.as_of:
                    count += 1
                    break
                selected += 1
                if selected == cfg.k:
                    break
        return count, len(override)

    result = []
    for mode in ("missing", "wrong"):
        published, size = run(mode, cfg.seed)
        values = [run(mode, i)[0] for i in range(1000)]
        result.append(
            [mode, published, f"{size}/{len(en)}", *np.percentile(values, [2.5, 50, 97.5]).round(3)]
        )
    return result


def lexical_ranker(en):
    # Match the supplied body-only BM25 control. The demo adds titles and filters tokens.
    def tokens(text):
        return re.findall("[a-z0-9]+", text.lower())

    docs = [Counter(tokens(c.text)) for c in en]
    df = Counter(t for d in docs for t in d)
    avg = sum(d.total() for d in docs) / len(en)

    def search(query):
        ts = tokens(query)
        scores = [
            sum(
                math.log(1 + (len(en) - df[t] + 0.5) / (df[t] + 0.5))
                * d[t]
                * 2.5
                / (d[t] + 1.5 * (0.25 + 0.75 * d.total() / avg))
                for t in ts
                if t in d
            )
            for d in docs
        ]
        return [en[i].chunk_id for i in np.argsort(-np.array(scores), kind="stable")[:4]]

    return search


def export_review(folder, queries, chunks, facts, flags, gold):
    from score_judgments import ANSWER, STATUS

    pool = {}
    core = set()
    rest = set()
    for (split, cond), group in queries.items():
        if split == "English":
            continue
        for f, ids, _ in group:
            v = facts[f]
            for i in ids:
                target = (chunks[i].scheme, chunks[i].version) == (v.scheme, v.current.version)
                d, w = flags(f, i)[:2]
                pool[f, i] = [
                    split,
                    f,
                    i,
                    v.current.value,
                    int(target),
                    int(d),
                    int(w),
                    int(i in gold[f]),
                ]
                if not target and not w:
                    rest.add((f, i))
                elif cond == "R3":
                    core.add((f, i))
    rng = random.Random(20261229)
    selected = sorted(core | set(rng.sample(sorted(rest), 20)))
    rng.shuffle(selected)
    folder.mkdir(parents=True, exist_ok=False)
    with (
        (folder / "reader.csv").open("w", encoding="utf-8-sig", newline="") as a,
        (folder / "key.csv").open("w", encoding="utf8", newline="") as b,
    ):
        reader, key = csv.writer(a), csv.writer(b)
        reader.writerow(
            [
                "row_id",
                "rule_asked_about",
                "answer_type",
                "passage",
                ANSWER,
                "value_stated",
                STATUS,
                "supporting_words",
                "note",
            ]
        )
        key.writerow(
            [
                "row_id",
                "tier",
                "split",
                "fact_id",
                "chunk_id",
                "benchmark_current_value",
                "target_version",
                "numeric_match_original",
                "numeric_match_with_words",
                "curated_reference",
            ]
        )
        for j, (f, i) in enumerate(selected, 1):
            reader.writerow(
                [j, facts[f].attribute, facts[f].kind, chunks[i].text, "", "", "", "", ""]
            )
            key.writerow([j, "core" if (f, i) in core else "audit", *pool[f, i]])


def generate(ret, facts, review):
    en = [c for c in ret.chunks if c.language == "en"]
    chunks = {c.chunk_id: c for c in en}

    def tokens(t):
        return set(re.findall("[a-z]{3,}", t.lower()))

    df = Counter(w for c in en for w in tokens(c.text))
    terms = {
        f: sorted((tokens(v.attribute) - STOP) & df.keys(), key=lambda w: (df[w], w))[:2]
        for f, v in facts.items()
    }
    gold = {f: {e.chunk_id for e in v.current.evidence} for f, v in facts.items()}

    @cache
    def flags(f, i):
        v = facts[f]
        c = chunks[i]
        d, w, u, e = check(c.text, v, terms[f])
        current = (v.scheme, v.current.version) == (c.scheme, c.version)
        return d, w, u, u and current, e and current

    for f, v in facts.items():
        for ref in v.current.evidence:
            if ref.quote not in chunks[ref.chunk_id].text or not check(ref.quote, v, terms[f])[1]:
                raise ValueError(f"Unmatched reference {f}")
    cfg = load_config(Path("configs/final/test-baseline-gemini-flash-lite.yaml"))
    with Path("paper/test/tables/answers.csv").open(encoding="utf8") as h:
        logs = defaultdict(list)
        for row, line in zip(
            csv.DictReader(h),
            Path("paper/audit_metadata.jsonl").read_text().splitlines(),
            strict=True,
        ):
            if row["mitigation"] == "none":
                logs[row["item_id"], row["language"], row["condition"]].append(
                    (json.loads(line)[4], row["label"])
                )
    languages = defaultdict(list)
    queries = defaultdict(list)
    depths = defaultdict(list)
    lexical = lexical_ranker(en)
    for split, items in [
        ("test", select_items(cfg, Path.cwd(), True)),
        ("dev", load_items(Path.cwd(), "dev")),
    ]:
        for _, item, lang, cond, pos in plan(cfg, items):
            if cond == "R0":
                continue
            f = item.fact_id
            ctx = select_context(ret, item, lang, cond, cfg, pos).chunks
            ids = [c.chunk_id for c in ctx]
            labels = logs[item.item_id, lang, cond]
            if split == "test" and (len(labels) != 2 or any(x != ids for x, _ in labels)):
                raise ValueError("Replay drift")
            if any(flags(f, i)[0] for i in ids) != _states(ctx, item.current.value):
                raise ValueError("Parser drift")
            queries[split, cond].append((f, ids, labels))
            if split == "test" and cond == "R3":
                languages[lang].append((f, ids, labels))
            if split == "test" and cond == "R1":
                q = item.questions[lang]
                ranked = [h.chunk.chunk_id for h in ret.search(q, 20, Filters(language="en"))]
                for k in (1, 2, 4, 8, 12, 20):
                    depths[k].append((f, ranked[:k], labels))
                if lang == "en":
                    queries["English", "BM25"].append((f, lexical(q), labels))
                    queries["English", "E5"].append((f, ids, labels))

    if review:
        export_review(review, queries, chunks, facts, flags, gold)

    def pairs(group, m):
        return [
            (f, any(flags(f, i)[m] for i in ids), bool(gold[f].intersection(ids)))
            for f, ids, _ in group
        ]

    summary = []
    for (split, cond), group in queries.items():
        for m, name in enumerate(["digits", "words", "unit", "version", "entity"]):
            rows = pairs(group, m)
            counts = table(rows)
            if m == 1 and counts[2]:
                raise ValueError("Containment failed")
            ci = interval(rows)
            sc = interval([(facts[f].scheme, x, y) for f, x, y in rows])
            summary.append(
                [
                    split,
                    cond,
                    name,
                    *counts,
                    f"{100 * sum(counts[1:3]) / len(rows):.1f}",
                    f"{ci[0]:.1f}-{ci[1]:.1f}",
                    f"{sc[0]:.1f}-{sc[1]:.1f}",
                ]
            )
    header = ["Both", "Number only", "Ref only", "Neither"]
    out = [
        "# Evidence checks (post hoc, exploratory)",
        "One query per item and language. Matchers are cumulative. Unit cues are heuristic, "
        "with zero words exempt. Version requires both scheme and version. Entity uses either "
        "of two rare attribute prefixes within 200 characters before or 60 after. BM25 uses "
        "body only, alphanumeric tokens, k1=1.5 and b=0.75. Percentile intervals resample "
        "whole facts or "
        "schemes 10,000 times with seed 20261229. Few clusters limit precision.",
        md_table(
            ["Split", "Search", "Matcher", *header, "Disagree %", "Fact CI", "Scheme CI"], summary
        ),
    ]
    base = queries["test", "R3"]
    unique = {(f, frozenset(ids)): (f, ids, labs) for f, ids, labs in base}
    out.append("## R3 sensitivity and automatic answer labels")
    diff = resample(pairs(base, 0), coverage=True)
    lo, hi = np.percentile(diff, [2.5, 97.5])
    out.append(
        f"Digits minus reference coverage, fact bootstrap 95% interval {lo:.1f} to "
        f"{hi:.1f} points. Exact ties in {np.mean(diff == 0):.1%} of draws."
    )
    slices = []
    for label, subset in [
        ("All", base),
        *sorted(languages.items()),
        *(
            (f"Without {scheme}", [r for r in base if facts[r[0]].scheme != scheme])
            for scheme in sorted({facts[f].scheme for f, _, _ in base} - {"kcc-miss"})
        ),
        (
            "Without two disputed KCC amounts",
            [
                r
                for r in base
                if r[0] not in {"kcc-short-term-loan-limit", "kcc-fisheries-allied-limit"}
            ],
        ),
        ("Without KCC", [r for r in base if facts[r[0]].scheme != "kcc-miss"]),
    ]:
        for m in (0, 1):
            slices.append([label, ["digits", "words"][m], *table(pairs(subset, m))])
    out.append(md_table(["Test queries", "Matcher", *header], slices))
    sensitivity = []
    for name, group in [
        ("All", base),
        ("Without KCC", [r for r in base if facts[r[0]].scheme != "kcc-miss"]),
    ]:
        for m, matcher in enumerate(["digits", "words", "reference"]):
            labels = Counter()
            selected = set()
            for (fact, x, y), (_, _, ls) in zip(pairs(group, min(m, 1)), group, strict=True):
                if y if m == 2 else x:
                    selected.add(fact)
                    labels.update(label for _, label in ls)
            sensitivity.append(
                [
                    name,
                    matcher,
                    len(selected),
                    labels.total(),
                    *[labels[k] for k in ("current", "outdated", "refusal", "other")],
                ]
            )
    out.append(
        md_table(
            ["Group", "Filter", "Facts", "Answers", "Current", "Stale", "Refusal", "Other"],
            sensitivity,
        )
    )
    out.append(
        md_table(
            ["Distinct fact and unordered IDs", *header],
            [[n, *table(pairs(unique.values(), i))] for i, n in enumerate(("digits", "words"))],
        )
    )
    out.append("## Cross-scheme occurrence, not verified false positives")
    for cond in ("R1", "R3"):
        group = queries["test", cond]
        rates = []
        for f in sorted({r[0] for r in group}):
            contexts = {
                frozenset(ids)
                for g, ids, _ in group
                if facts[g].scheme != facts[f].scheme
                and all(chunks[i].scheme != facts[f].scheme for i in ids)
            }
            rates.append(
                [np.mean([any(flags(f, i)[m] for i in ids) for ids in contexts]) for m in (0, 1)]
            )
        out.append(
            f"{cond} macro average over facts (digits, words), unordered sets: "
            + ", ".join(f"{v:.1%}" for v in np.mean(rates, axis=0))
        )
    collisions = []
    for f, v in facts.items():
        other = [c.chunk_id for c in en if c.scheme != v.scheme]
        collisions.append(
            [f, v.kind, len(other), *(sum(flags(f, i)[m] for i in other) for m in (0, 1))]
        )
    out.append(md_table(["Fact", "Kind", "Other tagged passages", "Digits", "Words"], collisions))
    for kind in ("inr", "counts", "percent"):
        rates = collision_rates(collisions, kind)
        out.append(
            f"Median words match for {kind} ({len(rates)} facts) is {np.median(rates):.1f}%."
        )
    depth = []
    for k, group in depths.items():
        for m, n in enumerate(["digits", "words"]):
            rows = pairs(group, m)
            depth.append(
                [
                    k,
                    n,
                    *table(rows),
                    round(100 * sum(x != y for _, x, y in rows) / len(rows), 1),
                    *interval(rows).round(1),
                ]
            )
    out.extend(
        [
            "## R1 depth",
            md_table(["k", "Matcher", *header, "%", "Low", "High"], depth),
            "## Expired retrievals in 168 queries, seeds 0-999, 25% target mask",
            "Percentiles describe mask variation only. The original seed is shown separately.",
            md_table(["Mode", "Original", "Masked", "2.5%", "Median", "97.5%"], masks(ret, en)),
        ]
    )
    Path("paper/evidence_checks.md").write_text(
        "\n\n".join(x.strip() for x in out) + "\n", encoding="utf8", newline="\n"
    )
    return depth, collisions, queries, pairs


def figure(depth, collisions, queries, pairs):
    import matplotlib.pyplot as plt

    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13, 3.6), layout="constrained")
    for i, (name, color) in enumerate([("Digits", "#364859"), ("Words", "#007b87")]):
        line = np.array([[r[0], *r[-3:]] for r in depth[i::2]])
        x, y, lo, hi = line.T
        b.errorbar(x, y, yerr=[y - lo, hi - y], color=color, label=name, marker="o", capsize=3)
        for j, split in enumerate(("test", "dev")):
            rows = pairs(queries[split, "R3"], i)
            left = 0
            for count, tint in zip(
                table(rows), ["#c6d7df", "#f1ae62", "#80ccc0", "#eee"], strict=True
            ):
                width = count * 100 / len(rows)
                a.barh(j * 2 + i, width, left=left, color=tint)
                if count:
                    a.text(
                        left + width / 2,
                        j * 2 + i,
                        str(count),
                        ha="center",
                        va="center",
                        fontsize=8,
                    )
                left += width
    a.invert_yaxis()
    a.set_yticks(range(4), ["Test digits", "Test words", "Dev digits", "Dev words"])
    a.set(title="R3 overlap", xlabel="Both / number only / ref only / neither (%)")
    b.set_xticks([1, 2, 4, 8, 12, 16, 20])
    b.legend(frameon=False)
    b.set(title="R1 disagreement (%)", xlabel="Depth k")
    for i, kind in enumerate(["inr", "percent", "counts"]):
        vals = collision_rates(collisions, kind)
        c.scatter(i + np.linspace(-0.18, 0.18, len(vals)), vals, color="#007b87", s=12)
        c.hlines(np.median(vals), i - 0.25, i + 0.25, color="#b84911")
    c.set_xticks(range(3), ["Rupees", "Percent", "Counts"])
    c.set_title("Other-scheme matches (%)")
    fig.savefig("paper/evidence_checks.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    import argparse
    from tempfile import TemporaryDirectory

    from audit_results import offline_inputs

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", required=True, action="store_true")
    parser.add_argument("--review", type=Path, help="New private folder for reader and key CSVs")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        figure(*generate(*offline_inputs(Path(tmp)), args.review))
