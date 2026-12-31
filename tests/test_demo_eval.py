"""Release checks with synthetic answers only."""

import json
from pathlib import Path

import pytest

from scripts.demo_eval import checkpoint, failures


def test_literal_match_alone_is_not_a_pass() -> None:
    row = dict(
        error=None,
        status=200,
        language="en",
        answer="24 months [1].",
        as_of="2025-01-01",
        resolved_as_of="2025-01-01",
        invalid_sources=[],
        kind="in-scope",
        declined=False,
        expected_found=["24"],
        markers=[1],
        checks={"citations_valid": True, "numbers": [{"verified": True, "value": "24"}]},
    )
    assert failures(row) == []
    assert "unverified_figure" in failures({**row, "expected_found": ["20"]})
    assert (
        failures(
            {
                **row,
                "expected_found": ["10 lakh"],
                "checks": {
                    "citations_valid": True,
                    "numbers": [{"verified": True, "value": "10,00,000"}],
                },
            }
        )
        == []
    )
    row["checks"] = {
        "citations_valid": True,
        "numbers": [{"verified": False}],
        "qualifier_issues": ["gold_boundary"],
    }
    assert failures(row) == ["unverified_figure", "gold_boundary"]


def test_wrong_script_in_decline() -> None:
    row = dict(
        error=None,
        status=200,
        language="hi",
        answer="Not covered.",
        as_of=None,
        invalid_sources=[],
        kind="out-of-scope",
        declined=True,
        checks={"numbers": []},
        citations=[],
        rule_versions=[],
        conflicts=[],
        markers=[],
    )
    assert failures(row) == ["missing_requested_script"]
    row["answer"] = "उत्तर उपलब्ध नहीं है।"
    assert failures(row) == []
    assert "numeric_decline" in failures({**row, "answer": "जुर्माना ₹50,000 है।"})
    assert "numeric_decline" in failures({**row, "checks": {"numbers": [{"verified": False}]}})


def test_checkpoint_retries_file_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "run.json"
    original = Path.replace
    calls = 0

    def locked_once(path: Path, target: Path) -> Path:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise PermissionError()
        return original(path, target)

    monkeypatch.setattr(Path, "replace", locked_once)
    checkpoint(out, [{"id": "A1"}])
    assert json.loads(out.read_text()) == [{"id": "A1"}]
