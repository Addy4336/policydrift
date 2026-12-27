import json
from datetime import date
from pathlib import Path

import pytest

from policydrift.citations.qualifiers import qualifier_issues, review_reference

GOLD = "The holding period of gold, unlisted securities is reduced from 36 months to 24 months."
LOAN = (
    "Tarun Plus is for those who have previously availed and "
    "successfully repaid loans under the Tarun category."
)
LIMIT = "Tarun Plus: Rs. 10 lakh and up to Rs. 20 lakhs."


@pytest.mark.parametrize(
    "answer,expected",
    [
        ("Gold requires at least 24 months [1].", True),
        ("Gold must be held for at least two years [1].", True),
        ("सोना कम से कम दो साल रखना होगा [1]।", True),
        ("સોનું બે વર્ષ કરતાં વધુ રાખવું જોઈએ [1].", True),
        ("सोना कम से कम २४ महीने रखना होगा [1]।", True),
        ("સોનું ૨૪ મહિના કરતાં વધુ રાખવું જોઈએ [1].", True),
        ("Gold: 24 months [1].", False),
        ("सोने की अवधि 24 महीने है [1]।", False),
        ("સોનાની અવધિ ૨ વર્ષ છે [1].", False),
        ("Gold requires more than 2 years [1].", True),
    ],
)
def test_gold_threshold(answer: str, expected: bool) -> None:
    assert bool(qualifier_issues("capital-gains", "v2", "gold", answer, [GOLD])) == expected


@pytest.mark.parametrize(
    "answer,expected",
    [
        ("Tarun Plus offers up to ₹20 lakh [2].", True),
        ("तरुण प्लस में ₹20 लाख तक मिलते हैं [2]।", True),
        ("તરુણ પ્લસ હેઠળ ₹20 લાખ સુધી મળે છે [2].", True),
        ("Anyone can get ₹20 lakh without repaying the Tarun loan [1].", True),
        ("Tarun Plus is for borrowers who successfully repaid their Tarun loan [1].", False),
        ("तरुण ऋण पूरा चुका चुके उधारकर्ताओं के लिए तरुण प्लस है [1]।", False),
        ("તરુણ લોન સંપૂર્ણ ચૂકવી હોય તેમને તરુણ પ્લસ મળે છે [1].", False),
        ("Tarun Plus is for borrowers who repaid their Tarun loan [2].", True),
        ("Shishu covers small loans.", False),
    ],
)
def test_tarun_eligibility(answer: str, expected: bool) -> None:
    assert bool(qualifier_issues("pm-mudra", "v2", "loan", answer, [LOAN, LIMIT])) == expected


def test_equality_question_needs_evidence_even_for_a_one_word_answer() -> None:
    question = "Does my gold qualify at exactly 24 months?"
    assert qualifier_issues("capital-gains", "v2", question, "Yes [1].", [GOLD]) == [
        "gold_boundary"
    ]
    assert not qualifier_issues(
        "capital-gains", "v2", question, "The passage does not specify that [1].", [GOLD]
    )


def test_earlier_mudra_version_and_unrelated_schemes() -> None:
    for scheme, version in [("pm-mudra", "v1"), ("pm-svanidhi", "v2")]:
        assert not qualifier_issues(scheme, version, "loan", "₹20 lakh [1].", [LIMIT])


def test_operator_must_match_the_cited_gold_rule() -> None:
    # Synthetic source isolates the operator check. It is never used as policy evidence.
    source = "Gold is long-term if held for more than 24 months."
    for answer, expected in [
        ("Gold is long-term after more than 2 years [1].", []),
        ("Gold is long-term after at least 2 years [1].", ["gold_boundary"]),
        ("Gold is long-term after more than 2 years [2].", ["gold_boundary"]),
    ]:
        assert qualifier_issues("capital-gains", "v2", "gold", answer, [source, GOLD]) == expected


def test_statutory_reference_follows_question_date() -> None:
    assert "2024" in review_reference("gold_boundary", date(2026, 3, 31))["title"]
    assert "2(101)" in review_reference("gold_boundary", date(2026, 4, 1))["title"]


@pytest.mark.parametrize(
    "row_id, scheme, expected",
    [
        ("A8", "capital-gains", "gold_boundary"),
        ("F1", "pm-mudra", "tarun_eligibility"),
    ],
)
def test_replay_archived_public_failures(row_id: str, scheme: str, expected: str) -> None:
    rows = json.loads(Path("docs/qa_live_2026-12-03b.json").read_text(encoding="utf8"))
    row = next(r for r in rows if r["id"] == row_id)
    passages = [c["excerpt"] for c in row["citations"]]
    assert expected in qualifier_issues(scheme, "v2", row["question"], row["answer"], passages)


def test_later_repayment_sentence_does_not_clear_universal_eligibility() -> None:
    answer = "All borrowers qualify. Those who repaid their Tarun loan can get Tarun Plus [1]."
    assert qualifier_issues("pm-mudra", "v2", "loan", answer, [LOAN]) == ["tarun_eligibility"]
