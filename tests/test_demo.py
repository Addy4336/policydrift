"""Citation validation and the demo agent (no network: retriever and LLM are stubbed)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from policydrift.citations import cited_ids, validate
from policydrift.demo import DemoService
from policydrift.ingest.build import Chunk
from policydrift.llm import LLMRequest, LLMResponse
from policydrift.retrieval.search import Filters, Hit, chunk_matches


def test_cited_ids_order_and_groups() -> None:
    assert cited_ids("Rs 25,000 [2]. Also [1, 3] and again [2]") == [2, 1, 3]
    assert cited_ids("no markers") == []


def test_odd_marker_styles_are_normalised() -> None:
    from policydrift.citations import normalise_markers

    assert normalise_markers("Rs 15,000【4】 and 【1, 2】 and [3†source]") == (
        "Rs 15,000[4] and [1, 2] and [3]"
    )
    assert validate("Rs 15,000【1】", ["Loan of Rs 15,000."]).numbers_verified


def test_validate_checks_markers_and_numbers() -> None:
    passages = ["The loan is Rs 25,000 for the second tranche.", "Rate is 12.5 per cent."]
    good = validate("The second loan is ₹25,000 [1].", passages)
    assert good.citations_valid and good.numbers_verified
    assert good.numbers[0].cited_in == [1]
    bad = validate("It is Rs 30,000 [3].", passages)
    assert bad.invalid_markers == [3] and not bad.citations_valid
    assert not bad.numbers_verified
    uncited = validate("It is Rs 25,000.", passages)
    assert uncited.uncited and not uncited.numbers[0].verified
    assert not validate("The passages do not contain this.", passages, says_no_answer=True).uncited


def test_validate_reads_indian_digits_and_lakh() -> None:
    passages = ["Loans up to Rs 20 lakh under Tarun Plus."]
    hi = validate("तरुण प्लस के तहत ₹२०,००,००० तक [1]", passages)  # noqa: RUF001
    assert hi.numbers and hi.numbers_verified


def _chunk(cid: str, version: str, start: date, end: date | None, text: str) -> Chunk:
    return Chunk.model_construct(
        chunk_id=cid,
        scheme="pm-svanidhi",
        version=version,
        effective_from=start,
        effective_to=end,
        language="en",
        title=f"PM SVANidhi {version}",
        source_url="https://pib.gov.in/x",
        posted_on=start,
        ministry="MoHUA",
        text=text,
    )


OLD = _chunk("s:v1:0", "v1", date(2020, 6, 1), date(2025, 7, 31), "First loan of Rs 10,000.")
NEW = _chunk("s:v2:0", "v2", date(2025, 8, 1), None, "First loan raised to Rs 15,000.")


class StubRetriever:
    def search(self, query: str, k: int, flt: Filters | None = None) -> list[Hit]:
        chunks = [c for c in (OLD, NEW) if flt is None or chunk_matches(c, flt)]
        return [Hit(c, 1.0, i) for i, c in enumerate(chunks[:k], start=1)]


class StubClient:
    def __init__(self) -> None:
        self.requests: list[LLMRequest] = []

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        return LLMResponse(text="The first loan is Rs 15,000 [1].", provider="groq", model="m")


def _service() -> tuple[DemoService, StubClient]:
    svc = DemoService(Path("."))
    client = StubClient()
    svc._retriever = StubRetriever()  # type: ignore[assignment]
    svc._client = client  # type: ignore[assignment]
    return svc, client


def test_ask_uses_in_force_version_and_flags_the_change() -> None:
    svc, client = _service()
    out = svc.ask("What is the first SVANidhi loan?", "en", date(2026, 11, 1))
    assert [c["version"] for c in out["citations"]] == ["v2"]  # old version filtered out (M-c)
    assert "2026-11-01" in (client.requests[0].system or "")  # date-stamped prompt (M-a1)
    assert out["rule_versions"][0]["version"] == "v2"
    assert out["conflicts"] and out["conflicts"][0]["superseded_version"] == "v1"
    assert out["checks"]["citations_valid"] and out["checks"]["numbers"][0]["verified"]
    # The only warning is the registry's "operational date to confirm" note on SVANidhi v2.
    assert out["rule_versions"][0]["date_status"] == "provisional"
    assert len(out["warnings"]) == 1 and "provisional" in out["warnings"][0]


def test_ask_on_a_past_date_uses_the_old_version() -> None:
    svc, _ = _service()
    out = svc.ask("What is the first SVANidhi loan?", "en", date(2024, 1, 1))
    assert [c["version"] for c in out["citations"]] == ["v1"]
    assert out["conflicts"][0]["note"].startswith("A newer version (v2)")
    # The stub answer says 15,000, which the v1 passage does not contain.
    assert out["warnings"] and not out["checks"]["numbers"][0]["verified"]


def test_api_endpoints(monkeypatch: Any) -> None:
    monkeypatch.setenv("POLICYDRIFT_WARMUP", "0")
    import api.main as api

    svc, _ = _service()
    monkeypatch.setattr(api, "service", lambda: svc)
    client = TestClient(api.app)
    assert client.get("/api/health").json()["status"] == "ok"
    r = client.post(
        "/api/ask", json={"question": "First loan?", "language": "hi", "as_of": "2026-11-01"}
    )
    assert r.status_code == 200 and r.json()["language"] == "hi"
    assert client.post("/api/ask", json={"question": "x"}).status_code == 422
    assert client.post("/api/ask", json={"question": "    "}).status_code == 422
    schemes = client.get("/api/schemes").json()
    assert any(s["id"] == "pm-svanidhi" for s in schemes)
    assert set(client.get("/api/examples").json()) == {"en", "hi", "gu"}
    assert "dev" in client.get("/api/results").json()


def test_dates_are_not_checked_as_figures() -> None:
    report = validate(
        "Raised to ₹20 lakh in Budget 2024-25, from 24 October 2024 [1].",
        ["The limit is Rs 20 lakh."],
    )
    assert [n.value for n in report.numbers] == ["2,000,000"] and report.numbers_verified


def test_routing_by_scheme_name_in_any_language() -> None:
    from policydrift.demo.routing import named_schemes

    assert named_schemes("પીએમ સ્વનિધિ યોજના હેઠળ પ્રથમ લોન")[0] == "pm-svanidhi"
    assert named_schemes("PM Swarnidhi first loan")[0] == "pm-svanidhi"
    assert named_schemes("मुद्रा योजना में अधिकतम ऋण")[0] == "pm-mudra"
    assert named_schemes("what is the weather") == []


def test_non_breaking_hyphen_years_are_dates() -> None:
    report = validate("₹1.25 lakh in FY 2024\u201125 [1]", ["The limit is Rs 1.25 lakh."])
    assert [n.value for n in report.numbers] == ["125,000"]


def test_declined_answer_shows_no_rule_version_or_sources() -> None:
    svc, client = _service()
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="The provided passages do not contain this.", provider="groq", model="m"
    )
    out = svc.ask("What do the 2026 census rules say?", "en", date(2026, 11, 1))
    assert out["declined"] and out["citations"] == [] and out["rule_versions"] == []
    assert out["conflicts"] == [] and "covers" in out["warnings"][0]


def test_no_answer_token_is_detected_and_stripped() -> None:
    svc, client = _service()
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="NO_ANSWER: આપેલ કોઈપણ પાસેજમાં આ નથી.", provider="groq", model="m"
    )
    out = svc.ask("Shipping rules 2026?", "gu", date(2026, 11, 1))
    assert out["declined"] and "પુષ્ટિ" in out["answer"] and out["rule_versions"] == []


def test_no_evidence_is_a_decline() -> None:
    svc, client = _service()
    out = svc.ask("First loan?", "en", date(2015, 1, 1))
    assert out["declined"] and out["answer"] and not client.requests
    assert not out["citations"] and not out["rule_versions"]


def test_explicit_decline_with_marker_has_no_attribution() -> None:
    svc, client = _service()
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="NO_ANSWER: This document [1] does not say.", provider="groq", model="m"
    )
    out = svc.ask("Shipping law?", "en", date(2026, 11, 1))
    assert out["declined"] and not out["citations"] and not out["rule_versions"]
    assert "[1]" not in out["answer"]


def test_explicit_decline_cannot_publish_an_uncited_amount() -> None:
    svc, client = _service()
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="NO_ANSWER: No cut is mentioned. The amount is ₹20 lakh.",
        provider="groq",
        model="m",
    )
    out = svc.ask("Why was the SVANidhi first loan cut?", "en", date(2026, 11, 1))
    assert out["declined"] and "20 lakh" not in out["answer"]


def test_figures_require_evidence_at_the_claim() -> None:
    passages = ["First loan Rs 15,000.", "Second loan Rs 25,000."]
    swapped = validate("First loan Rs. 25,000 [1]. Second loan Rs 15,000 [2].", passages)
    assert not any(n.verified for n in swapped.numbers)
    repeated = validate("First loan Rs. 15,000. [1] Another loan is Rs 15,000.", passages)
    assert not repeated.numbers_verified
    assert validate(
        "First loan Rs. 15,000. [1] Second loan Rs 25,000 [2].", passages
    ).numbers_verified


def test_duration_in_the_other_unit_is_verified() -> None:
    report = validate(
        "Gold must be held for more than 24 months (2 years) [1].",
        ["Gold is long-term if held for more than 24 months."],
    )
    assert report.numbers_verified, report.numbers
    hi = validate("सोना 2 साल [1]", ["held for more than 24 months"])
    assert hi.numbers_verified
    assert not validate("Rate is 2 percent [1].", ["held for 24 months"]).numbers_verified


def test_provisional_dates_are_flagged() -> None:
    svc, _ = _service()
    status, note = svc.date_status("pmuy-subsidy", "v4")
    assert status == "provisional" and note
    assert svc.date_status("pm-mudra", "v2")[0] in {"confirmed", "provisional"}
    assert svc.date_status("no-such-scheme", "v1") == ("confirmed", None)


def test_uncited_premise_correction_is_not_a_decline() -> None:
    svc, client = _service()
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="The passages do not mention a cut; the first loan was raised to Rs 15,000.",
        provider="groq",
        model="m",
    )
    out = svc.ask("Why was the SVANidhi first loan cut to Rs 5,000?", "en", date(2026, 11, 1))
    assert not out["declined"] and out["citations"] and out["checks"]["uncited"]


def test_rate_limited_main_model_falls_back() -> None:
    from policydrift.llm import LLMError

    svc, client = _service()
    seen: list[str] = []

    def complete(request: LLMRequest) -> LLMResponse:
        seen.append(request.model)
        if len(seen) == 1:
            raise LLMError("groq failed after 5 attempts: HTTP 429")
        return LLMResponse(
            text="The first loan is Rs 15,000 [1].", provider="groq", model=request.model
        )

    client.complete = complete  # type: ignore[method-assign]
    out = svc.ask("First SVANidhi loan?", "en", date(2026, 11, 1))
    assert seen == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
    assert out["model"] == "openai/gpt-oss-20b" and out["checks"]["numbers"][0]["verified"]


def test_duration_cannot_be_supported_by_loan_count() -> None:
    assert not validate("2 years [1].", ["24 loans in total."]).numbers_verified
    assert not validate("24 years [1].", ["24 months."]).numbers_verified


def test_api_surfaces_missing_tarun_qualification(monkeypatch: Any) -> None:
    import api.main as api

    svc, client = _service()
    passage = NEW.model_copy(update={"scheme": "pm-mudra", "text": "Tarun Plus: up to Rs 20 lakh."})
    monkeypatch.setattr(svc, "retrieve", lambda *args: ([passage], []))
    monkeypatch.setattr(api, "service", lambda: svc)
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="Tarun Plus offers up to Rs 20 lakh [1].", provider="groq", model="m"
    )
    result = (
        TestClient(api.app)
        .post("/api/ask", json={"question": "Who can get Tarun Plus?", "language": "en"})
        .json()
    )
    assert result["checks"]["qualifier_issues"] == ["tarun_eligibility"]
    assert result["checks"]["numbers"][0]["verified"]
    assert any("repaid" in warning for warning in result["warnings"])


def test_trace_links_response_to_safe_timings(monkeypatch: Any, capsys: Any) -> None:
    import api.main as api

    svc, _ = _service()
    monkeypatch.setattr(api, "service", lambda: svc)
    client = TestClient(api.app)
    private = "private-question-marker"
    response = client.post("/api/ask", json={"question": private, "language": "hi"})
    assert response.status_code == 200
    trace_id = response.headers["x-request-id"]
    log = capsys.readouterr().out
    assert response.json()["request_id"] == trace_id
    assert private not in log
    event = json.loads(log)
    assert event["request_id"] == trace_id
    assert event["route"] == "/api/ask" and event["status"] == 200
    assert set(event["stages_ms"]) == {"translation", "retrieval", "generation", "validation"}
    assert all(value >= 0 for value in event["stages_ms"].values())
    assert [a["cached"] for a in event["attempts"]] == [False, False]
    assert "generation;dur=" in response.headers["server-timing"]


def test_provider_failure_and_validation_errors_are_traceable(
    monkeypatch: Any, capsys: Any
) -> None:
    import api.main as api
    from policydrift.llm import LLMError

    svc, client = _service()

    def fail(request: LLMRequest) -> LLMResponse:
        raise LLMError("private-provider-error")

    monkeypatch.setattr(client, "complete", fail)
    monkeypatch.setattr(api, "service", lambda: svc)
    web = TestClient(api.app)
    response = web.post("/api/ask", json={"question": "PM SVANidhi first loan?"})
    assert response.status_code == 503
    record = capsys.readouterr().out
    assert "private-provider-error" not in record
    event = json.loads(record)
    assert event["request_id"] == response.headers["x-request-id"]
    assert [a["fallback"] for a in event["attempts"]] == [False, True]
    assert all(a["outcome"] == "error" for a in event["attempts"])
    invalid = web.post("/api/ask", json={"question": ""})
    assert invalid.status_code == 422
    assert invalid.headers["x-request-id"] != event["request_id"]


def test_concurrent_requests_keep_request_local_traces(monkeypatch: Any, capsys: Any) -> None:
    from concurrent.futures import ThreadPoolExecutor

    import api.main as api

    svc, _ = _service()
    monkeypatch.setattr(api, "service", lambda: svc)

    def send(lang: str) -> tuple[str, str]:
        r = TestClient(api.app).post(
            "/api/ask", json={"question": "PM SVANidhi?", "language": lang}
        )
        assert r.status_code == 200
        return r.headers["x-request-id"], lang

    with ThreadPoolExecutor(3) as pool:
        sent = dict(pool.map(send, ["en", "hi", "gu"]))
    assert len(sent) == 3
    for line in capsys.readouterr().out.splitlines():
        record = json.loads(line)
        language = sent.pop(record["request_id"])
        assert record["language"] == language
        assert ("translation" in record["stages_ms"]) == (language != "en")
    assert not sent


def test_offline_report_includes_cache_misses_and_failures() -> None:
    from scripts.trace_report import summarize

    def event(status: int, attempts: list[dict[str, object]]) -> str:
        return json.dumps(
            {
                "event": "demo.request",
                "route": "/api/ask",
                "status": status,
                "attempts": attempts,
                "elapsed_ms": 12.5,
            }
        )

    cached = {"cached": True, "outcome": "ok", "stage": "translation", "fallback": False}
    fresh = cached | {"cached": False, "stage": "generation"}
    failed = fresh | {"cached": None, "outcome": "error", "fallback": True}
    report = summarize(
        [
            "server ready",
            event(200, [cached]),
            event(200, [fresh]),
            event(200, [cached, fresh]),
            event(200, []),
            event(503, [failed]),
        ]
    )
    assert report["requests"] == 5 and report["requests_using_fallback"] == 1
    assert report["failed_model_attempts"] == {"generation": 1}
    for label in ["all_cached", "uncached", "mixed", "no_completion", "failed"]:
        assert report["latency_ms"][label] == {"n": 1, "p50": 12.5, "p95": 12.5}


def test_english_provider_refusal_is_localised() -> None:
    svc, client = _service()
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="The provided passages do not contain information about the Census Rules.",
        provider="groq",
        model="m",
    )
    for lang, word in (("hi", "पुष्टि"), ("gu", "પુષ્ટિ")):
        result = svc.ask("Census rules?", lang, date(2026, 11, 1))  # type: ignore[arg-type]
        assert result["declined"] and word in result["answer"]
        assert not result["citations"] and not result["checks"]["numbers"]


def test_disputed_kcc_amount_is_withheld_only_for_affected_version(monkeypatch: Any) -> None:
    svc, client = _service()
    client.complete = lambda request: LLMResponse(  # type: ignore[method-assign]
        text="The ceiling is Rs 5 lakh [1].", provider="groq", model="m"
    )
    chunk = NEW.model_copy(update={"scheme": "kcc-miss", "text": "Rs 5 lakh"})
    monkeypatch.setattr(svc, "retrieve", lambda *args: ([chunk], []))
    result = svc.ask("Interest subsidy ceiling?", "en")
    assert result["declined"] and "5 lakh" not in result["answer"]
    assert not result["citations"] and "KCC" in result["warnings"][0]
    chunk = chunk.model_copy(update={"scheme": "pm-mudra"})
    assert not svc.ask("Loan limit?", "en")["declined"]


def test_api_default_day_follows_india_at_utc_year_boundary(monkeypatch: Any) -> None:
    from policydrift.demo import service

    class Clock:
        @staticmethod
        def now(tz: Any) -> datetime:
            return datetime(2026, 12, 31, 20, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(service, "datetime", Clock)
    svc, _ = _service()
    assert svc.ask("First SVANidhi loan?", "en")["as_of"] == "2027-01-01"
    assert svc.schemes() == svc.schemes(date(2027, 1, 1))
    explicit = date(2024, 1, 1)
    assert svc.ask("First SVANidhi loan?", "en", explicit)["as_of"] == explicit.isoformat()
