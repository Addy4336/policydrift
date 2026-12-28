from dataclasses import replace

import pytest

from policydrift.analysis.data import Row
from scripts.audit_results import compare, overlap


def test_fact_signs_collapse_repeats_and_ignore_ties():
    old = Row("run", "model", "hi", "R3", "none", "id", "f", "outdated", 1, 10, None, None, True)
    new = replace(old, mitigation="M-b", label="current")
    other = replace(old, fact_id="g")
    tie = replace(new, fact_id="g")
    assert compare([(new, old), (new, old), (tie, other), (other, tie)]) == (1, 0, 0.5)
    with pytest.raises(ValueError, match="Mismatched"):
        compare([(new, replace(old, language="gu"))])


def test_equal_totals_can_hide_disagreement():
    assert overlap([(True, True), (True, False), (False, True), (False, False)]) == [
        4,
        1,
        1,
        1,
        1,
        "50.0%",
    ]
