import json
from pathlib import Path

import pytest

from scripts.build_comparison import comparison
from scripts.policy_update import approve, propose, replay_base


def test_reviewed_replay(tmp_path: Path) -> None:
    output = tmp_path / "timeline.json"
    replay_base(output)
    before = output.read_bytes()
    proposal = propose(
        output, "2161157", "2025-08-27", 25000, "second tranche loans increased up to ₹25,000"
    )
    assert proposal["previous"]["amount"] == 20000
    assert output.read_bytes() == before
    with pytest.raises(ValueError):
        approve(output, proposal, "")
    with pytest.raises(ValueError):
        approve(output, {**proposal, "id": "tampered"}, "QA")
    assert approve(output, proposal, "QA")
    rows = json.loads(output.read_text(encoding="utf-8"))
    assert [
        {k: row[k] for k in expected} for row, expected in zip(rows, comparison(), strict=True)
    ] == comparison()
    assert rows[-1]["reviewer"] == "QA"
    after = output.read_bytes()
    assert not approve(output, proposal, "QA")
    assert output.read_bytes() == after


@pytest.mark.parametrize(
    ("day", "amount", "quote"),
    [
        ("2022-04-27", 25000, "second tranche loans increased up to ₹25,000"),
        ("2025-08-27", 20000, "second tranche loans increased up to ₹25,000"),
        ("2025-08-27", 25000, "fabricated ₹25,000"),
    ],
)
def test_bad_proposals(tmp_path: Path, day: str, amount: int, quote: str) -> None:
    output = tmp_path / "timeline.json"
    replay_base(output)
    with pytest.raises(ValueError):
        propose(output, "2161157", day, amount, quote)
