import json

from scripts.build_comparison import OUTPUT, comparison


def test_published_comparison_matches_reviewed_evidence() -> None:
    assert json.loads(OUTPUT.read_text(encoding="utf-8")) == comparison()
