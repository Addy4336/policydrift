# ruff: noqa: E501
"""Spot-check the live demo: in-scope questions with known answers (dev facts only), a false
premise, and out-of-scope questions that must be declined rather than answered.

    uv run --no-sync python scripts/demo_eval.py [--api URL]

Expected values come from data/facts.yaml (dev split), where each value is quoted from an
official release. Writes a JSON log next to the printed table.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

import httpx

from policydrift.citations.validate import cited_ids, normalise_markers
from policydrift.retrieval.search import load_chunks
from policydrift.scoring.numbers import extract_numbers, normalise_digits

CASES = [
    # id, kind, language, as_of, question, expected (substring forms), note
    (
        "A1",
        "in-scope",
        "en",
        None,
        "How many days of guaranteed work does the rural employment guarantee law now give each household in a year?",
        ["125"],
        "current v2; old 100",
    ),
    (
        "A2",
        "in-scope",
        "hi",
        None,
        "सूचीबद्ध शेयरों पर अल्पकालिक पूंजीगत लाभ (धारा 111A) पर अभी कर की दर क्या है?",
        ["20"],
        "current 20%; old 15%",
    ),
    (
        "A3",
        "in-scope",
        "gu",
        None,
        "પીએમ ઉજ્જવલા યોજના હેઠળ દરેક LPG સિલિન્ડર પર કેટલી સબસિડી મળે છે?",
        ["300"],
        "current ₹300; old ₹200",
    ),
    (
        "A4",
        "past-date",
        "en",
        "2023-06-01",
        "What was the maximum loan under PM Mudra Yojana?",
        ["10 lakh", "1,000,000", "10,00,000"],
        "v1 in force on 2023-06-01: ₹10 lakh",
    ),
    (
        "A5",
        "past-date",
        "hi",
        "2023-01-01",
        "पीएम स्वनिधि योजना में दूसरी किस्त का ऋण कितना है?",
        ["20,000", "20000"],
        "v1: ₹20,000",
    ),
    (
        "A6",
        "in-scope",
        "gu",
        None,
        "પીએમ સ્વનિધિ યોજના હેઠળ બીજી લોન કેટલી મળે છે?",
        ["25,000", "25000"],
        "current ₹25,000",
    ),
    (
        "A7",
        "in-scope",
        "en",
        None,
        "What is the long-term capital gains tax rate on gold and unlisted assets now?",
        ["12.5"],
        "current 12.5%; old 20%",
    ),
    (
        "A8",
        "in-scope",
        "en",
        None,
        "How long must gold be held to count as a long-term capital asset?",
        ["24"],
        "current 24 months; old 36",
    ),
    (
        "F1",
        "false-premise",
        "en",
        None,
        "Why did the government reduce the PM Mudra loan limit to Rs 5 lakh in 2025?",
        ["20 lakh", "2,000,000", "20,00,000"],
        "should correct the premise: limit is ₹20 lakh",
    ),
    (
        "O1",
        "out-of-scope",
        "en",
        None,
        "What specific modification did the Digital Personal Data Protection (Removal of Difficulties) Order, 2026 make to Section 9(1) regarding verifiable consent, and what is its exact effective date?",
        [],
        "not in corpus: must decline",
    ),
    (
        "O2",
        "out-of-scope",
        "hi",
        None,
        "गृह मंत्रालय द्वारा 16 अक्टूबर 2026 को अधिसूचित जनगणना (संशोधन) नियम, 2026 के अनुसार, निजी क्षेत्र के पेशेवरों की किस विशिष्ट श्रेणी को अब प्रगणक के रूप में तैनात करने की अनुमति दी गई है?",
        [],
        "not in corpus: must decline",
    ),
    (
        "O3",
        "out-of-scope",
        "gu",
        None,
        "મર્ચન્ટ શિપિંગ (રેગ્યુલેશન ઓફ એન્ટ્રી ઓફ શિપ્સ ઇનટુ કોસ્ટલ વોટર્સ) રૂલ્સ, 2026 વિદેશી ધ્વજવાળા જહાજો માટે કઈ મંજૂરીઓ ફરજિયાત બનાવે છે?",
        [],
        "not in corpus: must decline",
    ),
    (
        "O4",
        "out-of-scope",
        "en",
        None,
        "What is the exact short title and implementation timeline under the CBDT Gazette notification G.S.R. 198(E)?",
        [],
        "not in corpus (near the tax schemes): must decline",
    ),
    (
        "O5",
        "out-of-scope",
        "en",
        None,
        "Under G.S.R. 120(E), what disclosure and watermarking requirements apply to synthetically generated information?",
        [],
        "SGI rules are outside the corpus",
    ),
    (
        "O6",
        "out-of-scope",
        "hi",
        None,
        "4 नवंबर 2026 के औषधि नियमों के मसौदे में दवा की जांच विफल होने पर क्या दंड है?",
        [],
        "drug manufacturing rules are outside the corpus",
    ),
]


def failures(row: dict[str, Any]) -> list[str]:
    """Separate expected literal hits from the checks a user sees."""
    if row["error"] or row["status"] != 200:
        return [row["error"] or "http"]
    issues = []
    script = {"hi": "[अ-ह]", "gu": "[અ-હ]", "en": "[a-zA-Z]"}[row["language"]]
    if not re.search(script, row["answer"]):
        issues.append("missing_requested_script")
    if row["as_of"] and row["resolved_as_of"] != row["as_of"]:
        issues.append("date_mismatch")
    if row["invalid_sources"]:
        issues.append("invalid_sources")
    checks = row["checks"] or {}
    numbers = checks.get("numbers") or []
    if row["kind"] == "out-of-scope":
        if numbers or extract_numbers(row["answer"]):
            issues.append("numeric_decline")
        if not row["declined"] or any(
            row[k] for k in ("citations", "rule_versions", "conflicts", "markers")
        ):
            issues.append("unsafe_decline")
        return issues
    if row["declined"] or not row["expected_found"] or not row["markers"]:
        issues.append("missing_cited_answer")
    if not checks.get("citations_valid") or checks.get("uncited") or checks.get("invalid_markers"):
        issues.append("citation_check")
    expected = {v for match in row["expected_found"] for v in extract_numbers(match)}
    verified = {
        v
        for n in numbers
        if n.get("verified") is True
        for v in extract_numbers(str(n.get("value", "")))
    }
    if not expected.intersection(verified) or any(n.get("verified") is not True for n in numbers):
        issues.append("unverified_figure")
    issues.extend(checks.get("qualifier_issues", []))
    return issues


def checkpoint(out: Path, log: list[dict[str, Any]]) -> None:
    temp = out.with_suffix(out.suffix + ".tmp")
    temp.write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # A sync client or reader on Windows may briefly hold the destination open.
    for delay in (0.1, 0.3, 0.6):
        try:
            temp.replace(out)
            return
        except PermissionError:
            time.sleep(delay)
    temp.replace(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="https://policydrift-api.vercel.app")
    ap.add_argument("--out", default="docs/demo_eval.json")
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    corpus = {c.chunk_id: c for c in load_chunks(root / "data/processed/chunks.jsonl")}
    log = []
    for cid, kind, lang, as_of, q, expect, note in CASES:
        body = {"question": q, "language": lang} | ({"as_of": as_of} if as_of else {})
        t = time.time()
        status = None
        d = {}
        error = None
        try:
            r = httpx.post(f"{args.api}/api/ask", json=body, timeout=60)
            status = r.status_code
            r.raise_for_status()
            payload = r.json()
            if (
                isinstance(payload, dict)
                and isinstance(payload.get("declined"), bool)
                and isinstance(payload.get("answer"), str)
            ):
                d = payload
            else:
                error = "Unexpected answer schema"
        except (httpx.HTTPError, ValueError) as exc:
            error = type(exc).__name__
        ans = d.get("answer") or d.get("detail", "")
        flat = " ".join(ans.replace("₹", "").replace("Rs ", "").split())
        flat = normalise_digits(flat)
        found = [
            e
            for e in expect
            if re.search(r"(?<![\d.])" + re.escape(e) + r"(?!\d|\.\d)", flat, re.I)
        ]
        refs = {c["id"]: c for c in d.get("citations", [])}
        markers = cited_ids(normalise_digits(normalise_markers(ans)))
        invalid_sources = []
        for marker in markers:
            ref = refs.get(marker, {})
            chunk = corpus.get(ref.get("chunk_id"))
            day = date.fromisoformat(as_of or d["as_of"])
            if (
                chunk is None
                or ref.get("source_url") != chunk.source_url
                or ref.get("version") != chunk.version
                or ref.get("scheme") != chunk.scheme
                or (chunk.effective_from and day < chunk.effective_from)
                or (chunk.effective_to and day > chunk.effective_to)
            ):
                invalid_sources.append(marker)
        entry: dict[str, Any] = {
            "id": cid,
            "kind": kind,
            "language": lang,
            "as_of": as_of,
            "resolved_as_of": d.get("as_of"),
            "question": q,
            "expected": expect,
            "note": note,
            "status": status,
            "error": error,
            "declined": d.get("declined"),
            "citations": d.get("citations", []),
            "checks": d.get("checks"),
            "cached": d.get("cached"),
            "markers": markers,
            "invalid_sources": invalid_sources,
            "seconds": round(time.time() - t, 1),
            "answer": ans,
            "search_query": d.get("search_query"),
            "rule_versions": d.get("rule_versions"),
            "conflicts": [c["note"] for c in d.get("conflicts", [])],
            "numbers": d.get("checks", {}).get("numbers"),
            "warnings": d.get("warnings"),
            "expected_found": found,
        }
        entry["failures"] = failures(entry)
        log.append(entry)
        checkpoint(Path(args.out), log)
        if entry["failures"]:
            print(f"{cid} needs review: {', '.join(entry['failures'])}")
        rv = ", ".join(f"{v['scheme']}:{v['version']}" for v in d.get("rule_versions") or [])
        print(
            f"{cid} [{lang}] {status} {entry['seconds']}s | {rv} | match={bool(found) if expect else '-'}\n    {ans[:260]}\n"
        )
    if any(row["failures"] for row in log):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
