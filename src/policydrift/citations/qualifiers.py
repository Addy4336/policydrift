"""Review flags for the demo's Tarun Plus and gold v2 evidence.

These checks cover specific wording and source passages. Silence is not an
entailment verdict. They never run in the frozen benchmark scoring pipeline.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date
from typing import Literal

from policydrift.citations.validate import cited_ids, normalise_markers
from policydrift.scoring.numbers import extract_numbers, normalise_digits

Issue = Literal["gold_boundary", "tarun_eligibility", "tarun_evidence"]

_GOLD = re.compile(r"\bgold\b|सोना|सोने|स्वर्ण|સોનું|સોના|સુવર્ણ", re.I)
_DURATION = (
    r"(?<![\d.])(?:24\s*[- ]?(?:months?|महीन(?:े|ों|ा)|माह|મહિના(?:ઓ)?|મહિને)"
    r"|(?:2|two|दो|બે)\s*[- ]?(?:years?|वर्ष|साल|વર્ષ))"
)
# Record the side of the boundary as well as the duration. Inclusive and
# exclusive limits share the same numeric value.
_OPERATORS = {
    "ge": (r"at least|कम से कम|न्यूनतम|ઓછામાં ઓછા|>=|≥", r"or more|or longer|या अधिक|કે તેથી વધુ"),
    "gt": (r"more than|over|>(?!=)", r"से (?:अधिक|ज्यादा|ज़्यादा)|(?:કરતાં|કરતા|થી) વધુ"),
    "le": (r"at most|up to|अधिकतम|વધુમાં વધુ|<=|≤", r"or less|or fewer|तक|સુધી"),
    "lt": (r"less than|under|<(?!=)", r"से कम|(?:કરતાં|કરતા|થી) ઓછા"),
    "eq": (r"exactly|ठीक|બરાબર|ચોક્કસ", None),
}
_BOUNDARIES = {
    op: re.compile(
        rf"(?:{prefix})\s*{_DURATION}" + (rf"|{_DURATION}\s*(?:{suffix})" if suffix else ""),
        re.I,
    )
    for op, (prefix, suffix) in _OPERATORS.items()
}
_LONG_TERM = re.compile(r"long[- ]term|दीर्घकालि[कन]|લાંબા ગાળા|દીર્ઘકાલીન", re.I)
_UNRESOLVED = re.compile(
    r"cannot (?:tell|determine)|(?:does not|doesn't) (?:specify|say|establish)|"
    r"स्पष्ट नहीं|पुष्टि नहीं|સ્પષ્ટ નથી|પુષ્ટિ થતી નથી",
    re.I,
)
_PLUS = re.compile(r"tarun[\s-]*(?:plus|\+)|तरुण\s*प्लस|તરુણ\s*પ્લસ", re.I)
_BASE = re.compile(r"\btarun\b|तरुण|તરુણ", re.I)
_REPAID = re.compile(
    r"\brepaid\b|paid (?:off|back|in full)|चुका चुके|चुका दिया|चुकाया|चुकाई|चुकता कर|"
    r"ચૂકવી|ચૂકવેલી|ચૂકવી દીધી",
    re.I,
)
_NEGATED = re.compile(
    r"\b(?:without|anyone|anybody|not|never|no prior)\b|बिना|नहीं|कोई भी|"
    r"વગર|વિના|નથી|કોઈપણ",
    re.I,
)
_UNIVERSAL = re.compile(
    r"\b(?:all borrowers|anyone|every borrower|first[- ]time borrowers) (?:can|qualif|are eligible)"
    r"|सभी उधारकर्ता पात्र|कोई भी ले सकता|બધા લેનારા પાત્ર|કોઈપણ લઈ શકે",
    re.I,
)
_TARUN_SOURCE = "successfully repaid loans under the tarun category"


def qualifier_issues(
    scheme: str, version: str, question: str, answer: str, passages: Sequence[str]
) -> list[Issue]:
    if version != "v2":
        return []
    text = normalise_digits(normalise_markers(answer))
    question = normalise_digits(question)
    topic = question + " " + text
    claims = re.split(r"(?<=[.!?।])\s+|\n+", text)

    if scheme == "capital-gains" and _GOLD.search(topic):
        # The captured v2 PIB releases describe a change of duration. They give
        # no equality case for gold. A correct legal conclusion can still lack
        # support in this particular corpus.
        for claim in claims:
            if _UNRESOLVED.search(claim):
                continue
            for pattern in _BOUNDARIES.values():
                if not pattern.search(claim):
                    continue
                # Accept only a direct, same-subject long-term rule in a cited
                # English sentence. A number elsewhere in the passage cannot
                # establish which side of the boundary applies.
                sources = (
                    sentence
                    for i in cited_ids(claim)
                    if 1 <= i <= len(passages)
                    for sentence in re.split(r"[.!?;\n]", passages[i - 1])
                )
                if not (
                    _LONG_TERM.search(claim)
                    and any(
                        _GOLD.search(s)
                        and _LONG_TERM.search(s)
                        and pattern.search(s)
                        and not re.search(r"\b(?:not|except|unless|short[- ]term)\b", s, re.I)
                        for s in sources
                    )
                ):
                    return ["gold_boundary"]
        if (
            any(p.search(question) for p in _BOUNDARIES.values())
            and not any(p.search(text) for p in _BOUNDARIES.values())
            and not _UNRESOLVED.search(text)
        ):
            return ["gold_boundary"]
        return []

    if scheme != "pm-mudra" or not (_PLUS.search(topic) or 2_000_000 in extract_numbers(text)):
        return []
    # The previous loan must be Tarun. Naming Tarun Plus next to a reference
    # to an unrelated loan repayment does not establish that condition.
    if _UNIVERSAL.search(text):
        return ["tarun_eligibility"]
    condition_found = False
    supported = False
    for claim in claims:
        if _REPAID.search(claim) and _BASE.search(_PLUS.sub("", claim)):
            if _NEGATED.search(claim):
                return ["tarun_eligibility"]
            condition_found = True
            supported |= any(
                _TARUN_SOURCE in " ".join(passages[i - 1].casefold().split())
                for i in cited_ids(claim)
                if 1 <= i <= len(passages)
            )
    if not condition_found:
        return ["tarun_eligibility"]
    return [] if supported else ["tarun_evidence"]


def review_reference(issue: Issue, day: date) -> dict[str, str]:
    """Primary reading for review, separate from the retrieved citation IDs."""
    if issue != "gold_boundary":
        return {
            "title": "PIB · PMMY (2024)",
            "url": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2069170",
        }
    if day >= date(2026, 4, 1):
        return {
            "title": "Income-tax Act, 2025 · § 2(101)(a)",
            "url": "https://www.incometaxindia.gov.in/documents/d/guest/"
            "income_tax_act_2025_as_amended_by_fa_act_2026-pdf#page=21",
        }
    return {
        "title": "CBDT · Capital gains FAQ (2024)",
        "url": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2036604",
    }
