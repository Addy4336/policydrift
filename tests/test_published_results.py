"""Verify the public outcome counts without loading benchmark questions or raw responses."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1] / "paper"


def test_final_report_matches_export_and_manifest() -> None:
    root = ROOT / "test"
    manifest = yaml.safe_load((ROOT / "runs.test.yaml").read_text(encoding="utf8"))
    counts = defaultdict(Counter)
    seen = set()
    runs = set()
    with (root / "tables/answers.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["mitigation"], row["condition"], row["model"])
            slot = (*key, row["item_id"], row["language"])
            assert slot not in seen
            seen.add(slot)
            counts[key]["missing" if row["label"] == "unresolved" else row["label"]] += 1
            runs.add("runs/" + row["run"])
    assert runs == set(manifest["runs"])
    report = (root / "results.md").read_text(encoding="utf8")
    for table in (root / "tables").glob("*.md"):
        assert table.read_text(encoding="utf8").strip() in report
    lines = (root / "tables/label_distribution.md").read_text(encoding="utf8").splitlines()
    for line in lines[2:]:
        mitigation, condition, model, n, current, outdated, refusal, other, missing, rate = (
            part.strip() for part in line.strip("|").split("|")
        )
        c = counts.pop((mitigation, condition, model))
        assert c == Counter(
            current=int(current),
            outdated=int(outdated),
            refusal=int(refusal),
            other=int(other),
            missing=int(missing),
        )
        assert int(n) == c.total() - int(missing)
        assert rate == f"{int(outdated) / int(n):.1%}"
    assert not counts
