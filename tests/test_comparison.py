import json
from pathlib import Path

from scripts.build_comparison import OUTPUT, comparison
from scripts.policy_update import approve, encode, propose


def test_published_comparison_matches_reviewed_evidence(tmp_path: Path) -> None:
    published = json.loads(OUTPUT.read_text(encoding="utf-8"))
    expected = tmp_path / "expected.json"
    expected.write_text(encode(comparison()), encoding="utf-8")
    for row in published[2:]:
        change = propose(
            expected, row["url"].split("=")[-1], row["start"], row["amount"], row["quote"]
        )
        assert approve(expected, change, row["reviewer"])
    assert json.loads(expected.read_text(encoding="utf-8")) == published
