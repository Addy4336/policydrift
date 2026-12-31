"""The demo agent: version-aware RAG with validated citations and rule-change flags.

It applies the two mitigations that worked on the dev split:

- **M-c, version-filtered retrieval:** only chunks in force on the as-of date are given to the
  model, so a superseded rule cannot be quoted as current.
- **M-a1, date-stamped prompt:** the model is told the as-of date and to answer with the version
  in force then.

A second, unfiltered search finds superseded (or not yet in force) versions of the same schemes;
those are not shown to the model but are returned as ``conflicts`` so the user sees that the rule
changed. The rate-limited demo client caches completions in memory.
Only embedding vectors use the separate demo cache directory.
"""

from __future__ import annotations

import shutil
import time
from collections import OrderedDict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Literal

from policydrift.agents.mitigations import system_for
from policydrift.citations import normalise_markers, validate
from policydrift.citations.qualifiers import qualifier_issues, review_reference
from policydrift.citations.validate import strip_markers
from policydrift.db import read_env_file
from policydrift.demo.lexical import LexicalRetriever
from policydrift.demo.routing import pick_scheme
from policydrift.demo.tracing import stage, traced_completion
from policydrift.experiments.prompts import LANGUAGE_NAMES, format_passages
from policydrift.ingest.build import Chunk
from policydrift.ingest.registry import Registry, load_registry
from policydrift.llm import LLMClient, LLMError, LLMRequest, LLMResponse, ResponseCache
from policydrift.llm.client import KEY_VARS, load_models
from policydrift.retrieval.embed import (
    DEFAULT_MODEL,
    MODELS,
    EmbeddingCache,
    SentenceTransformerEmbedder,
)
from policydrift.retrieval.search import Filters, Retriever, load_chunks
from policydrift.scoring.numbers import extract_numbers

# Policy dates follow Indian civil time even when a serverless worker runs in UTC.
IST = timezone(timedelta(hours=5, minutes=30))

Language = Literal["en", "hi", "gu"]

PROMPT = (
    "Use the passages below to answer. After every figure or rule you state, cite the passage "
    "it comes from in square brackets, for example [1] or [2]. Use only these passages; do not "
    "guess. Cite each sentence containing a number separately, even when repeating a "
    "figure. Omit unrelated figures, additional tranches and historical comparisons unless "
    "requested. Keep the answer concise and preserve all applicable conditions.\n"
    "- If the question assumes an unsupported figure or change, check whether the passages "
    "give the actual rule for the scheme and category asked about. If they do, lead with that "
    "rule, its eligibility conditions and citations. Then explain that the premise is unsupported. "
    "Use the answer format for these corrections even if the passages never mention the alleged "
    "change. Do not infer a motive. Preserve threshold wording and exceptions.\n"
    "- With every figure, state the conditions the passage attaches to it: who qualifies, any "
    "prior requirement (for example a loan that must first be repaid), and which side of a "
    'threshold or duration counts, in the passage\'s own words ("more than", "up to", '
    '"at least"). Do not add conditions the passage does not state.\n'
    "- Reserve NO_ANSWER: for questions the passages cannot answer at all. After this marker, "
    "give a one-sentence refusal without figures or citations.\n\n"
    "{passages}\n\nQuestion: {question}\n\n"
    "Write the whole reply in {language_name}. Answer the question directly in at most three "
    "sentences unless a list is requested. Cite each factual sentence. Never repeat an "
    "unsupported amount from the question. For a maximum loan, cite the repayment requirement "
    "for the highest tier if present. Include holding periods that determine the "
    "applicable rate, even if not asked. Do not "
    "infer eligibility from uptake statistics or an inclusive boundary from a bare duration."
)
TRANSLATE_SYSTEM = (
    "Translate the user's question about an Indian government scheme into English. Keep scheme "
    "names and numbers as they are. Output only the English question, on one line."
)
NO_ANSWER_TOKEN = "NO_ANSWER"
# Registry notes that mark a version's effective dates as not yet checked against the primary
# instrument (data/schemes.yaml). Such versions are shown as "dates provisional".
PROVISIONAL_MARKERS = (
    "confirm",
    "placeholder",
    "not established",
    "unknown",
    "not been checked",
)
NO_ANSWER_HINTS = (
    "do not contain",
    "does not contain",
    "not contain the answer",
    "not mentioned",
    "no information",
    "उपलब्ध नहीं",
    "नहीं है",
    "ઉપલબ્ધ નથી",
    "માહિતી નથી",
)

# Interface messages in the question's language (Hindi and Gujarati need a native review).
MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "decline": "I could not verify an answer from these sources.",
        "kcc_conflict": (
            "The archive cannot reliably distinguish the KCC loan limit from the interest "
            "subsidy ceiling. Confirm the applicable limit with the lender."
        ),
        "gold_boundary": (
            "Check the holding-period boundary. The reviewed gold passage gives a "
            "duration. Verify whether exactly 24 months qualifies before relying on "
            "this wording."
        ),
        "tarun_eligibility": (
            "Check eligibility for Tarun Plus. The official release specifies borrowers "
            "who successfully repaid a previous Tarun loan."
        ),
        "tarun_evidence": (
            "The citation for the repayment condition needs verification against the "
            "Tarun Plus release."
        ),
        "no_passage": "No official passage in force on this date matched the question.",
        "not_covered": "The official releases in this assistant do not answer this question. It "
        "covers {n} schemes; see the Schemes page.",
        "invalid_marker": "The answer cites a passage number that was not provided.",
        "uncited": "The answer does not cite any source; treat it with care.",
        "unverified": "Some figures were not found in the cited sources: {values}",
        "provisional": "The effective dates of {versions} are provisional: they have not been "
        "checked against the primary order, so an answer for a date near the change may be wrong.",
        "older": "An older version ({v}) applied until {end}. The answer uses the version in "
        "force on {day} ({cur}).",
        "newer": "A newer version ({v}) takes effect from {start}.",
    },
    "hi": {
        "decline": "इन स्रोतों से उत्तर की पुष्टि नहीं हो सकी।",
        "kcc_conflict": (
            "इन स्रोतों से केसीसी ऋण सीमा और ब्याज सब्सिडी की सीमा का अंतर स्पष्ट नहीं है। "
            "लागू सीमा की पुष्टि बैंक से करें।"
        ),
        "gold_boundary": (
            "धारण अवधि की सीमा जाँचें। सोने के बारे में अंश में अवधि दी गई है। ठीक 24 "
            "महीने होने पर कौन सा नियम लागू होगा, इसकी पुष्टि करें।"
        ),
        "tarun_eligibility": (
            "तरुण प्लस की पात्रता जाँचें। आधिकारिक विज्ञप्ति के अनुसार उधारकर्ता ने "
            "पहले का तरुण ऋण सफलतापूर्वक चुकाया हो।"
        ),
        "tarun_evidence": ("ऋण चुकाने की शर्त के लिए दिए गए संदर्भ की पुष्टि तरुण प्लस की विज्ञप्ति से करें।"),
        "no_passage": "इस तारीख़ को लागू कोई आधिकारिक अंश इस प्रश्न से मेल नहीं खाया।",
        "not_covered": "इस सहायक के आधिकारिक दस्तावेज़ इस प्रश्न का उत्तर नहीं देते। यह {n} "
        "योजनाओं को कवर करता है; योजनाएँ पृष्ठ देखें।",
        "invalid_marker": "उत्तर ऐसे अंश संख्या का हवाला देता है जो दिया ही नहीं गया था।",
        "uncited": "उत्तर किसी स्रोत का हवाला नहीं देता; सावधानी से देखें।",
        "unverified": "कुछ आँकड़े उद्धृत स्रोतों में नहीं मिले: {values}",
        "provisional": "{versions} की लागू होने की तारीख़ें अस्थायी हैं: इन्हें मूल आदेश से "
        "जाँचा नहीं गया है, इसलिए बदलाव की तारीख़ के आसपास का उत्तर गलत हो सकता है।",
        "older": "पुराना संस्करण ({v}) {end} तक लागू था। उत्तर {day} को लागू संस्करण ({cur}) पर आधारित है।",
        "newer": "नया संस्करण ({v}) {start} से लागू होता है।",
    },
    "gu": {
        "decline": "આ સ્રોતોમાંથી જવાબની પુષ્ટિ થઈ શકી નથી.",
        "kcc_conflict": (
            "આ સ્રોતોમાં કિસાન ક્રેડિટ કાર્ડની લોન મર્યાદા અને વ્યાજ સહાયની મર્યાદા "
            "વચ્ચેનો તફાવત સ્પષ્ટ નથી. લાગુ મર્યાદા માટે બેંક સાથે તપાસ કરો."
        ),
        "gold_boundary": (
            "ધારણ અવધિની મર્યાદા તપાસો. સોના વિશેના અંશમાં અવધિ આપેલી છે. બરાબર 24 "
            "મહિના થાય ત્યારે કયો નિયમ લાગુ પડે છે તેની પુષ્ટિ કરો."
        ),
        "tarun_eligibility": (
            "તરુણ પ્લસની પાત્રતા તપાસો. સત્તાવાર જાહેરાત મુજબ લેનારે અગાઉની તરુણ લોન "
            "સફળતાપૂર્વક ચૂકવી હોવી જોઈએ."
        ),
        "tarun_evidence": "લોનની ચુકવણીની શરત માટે આપેલો સંદર્ભ તરુણ પ્લસની જાહેરાત સાથે ચકાસો.",
        "no_passage": "આ તારીખે અમલમાં રહેલો કોઈ સત્તાવાર અંશ આ પ્રશ્ન સાથે મેળ ખાતો નથી.",
        "not_covered": "આ સહાયકના સત્તાવાર દસ્તાવેજો આ પ્રશ્નનો જવાબ આપતા નથી. તે {n} "
        "યોજનાઓને આવરી લે છે; યોજનાઓ પેજ જુઓ.",
        "invalid_marker": "જવાબ એવા અંશ નંબરનો ઉલ્લેખ કરે છે જે આપવામાં આવ્યો ન હતો.",
        "uncited": "જવાબમાં કોઈ સ્રોતનો ઉલ્લેખ નથી; સાવધાનીથી જુઓ.",
        "unverified": "કેટલાક આંકડા ઉલ્લેખિત સ્રોતોમાં મળ્યા નથી: {values}",
        "provisional": "{versions} ની અમલ તારીખો કામચલાઉ છે: તેને મૂળ આદેશ સાથે ચકાસવામાં આવી "
        "નથી, તેથી ફેરફારની તારીખની આસપાસનો જવાબ ખોટો હોઈ શકે છે.",
        "older": "જૂનું સંસ્કરણ ({v}) {end} સુધી અમલમાં હતું. જવાબ {day} ના રોજ અમલમાં રહેલા "
        "સંસ્કરણ ({cur}) પર આધારિત છે.",
        "newer": "નવું સંસ્કરણ ({v}) {start} થી અમલમાં આવે છે.",
    },
}


@dataclass(frozen=True)
class DemoSettings:
    model_key: str = "groq-gpt-oss"  # key in configs/models.yaml
    # Used when the main model is rate-limited (free tiers limit tokens per minute per model).
    fallback_model_key: str | None = "groq-gpt-oss-20b"
    # Passages shown to the model. Retrieval is limited to one scheme, so 8 passages stay on
    # topic; with 4, the passage stating the current SVANidhi loan amounts is often missed (the
    # retrieval failure the dev split exposed).
    k: int = 8
    k_conflicts: int = 12  # search depth for scheme routing and rule-change flags
    doc_language: str = "en"  # passages in English for every question language, as in the study
    max_tokens: int = 2048
    # "dense" (e5-base, as in the research) or "lexical" (BM25, for free hosting tiers that
    # cannot hold the embedding model in memory).
    retriever: str = "dense"
    cache_dir: Path | None = None  # default: <root>/.cache/demo


def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _in_force(chunk: Chunk, day: date) -> bool:
    starts_ok = chunk.effective_from is None or chunk.effective_from <= day
    ends_ok = chunk.effective_to is None or day <= chunk.effective_to
    return starts_ok and ends_ok


def _excerpt(text: str, limit: int = 420) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def _fail_on_backoff(seconds: float) -> None:
    # The shared client sleeps even after its last attempt. Free the HTTP worker
    # on provider backoff or local rate limits and let complete() try the fallback.
    raise LLMError("Demo provider temporarily unavailable")


class _DemoCache(ResponseCache):
    """Bound process memory and keep prompts and completions out of SQLite."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._responses: OrderedDict[str, LLMResponse] = OrderedDict()

    def get(self, request: LLMRequest) -> LLMResponse | None:
        key = request.cache_key()
        with self._lock:
            response = self._responses.get(key)
            if response is None:
                return None
            self._responses.move_to_end(key)
            return response.model_copy(update={"cached": True})

    def put(self, request: LLMRequest, response: LLMResponse) -> None:
        key = request.cache_key()
        with self._lock:
            self._responses[key] = response.model_copy()
            self._responses.move_to_end(key)
            if len(self._responses) > 256:
                self._responses.popitem(last=False)

    def __len__(self) -> int:
        with self._lock:
            return len(self._responses)

    def close(self) -> None:
        with self._lock:
            self._responses.clear()


class DemoService:
    def __init__(self, root: Path, settings: DemoSettings | None = None) -> None:
        self.root = root
        self.settings = settings or DemoSettings()
        self.registry: Registry = load_registry(root / "data" / "schemes.yaml")
        self.chunks = load_chunks(root / "data" / "processed" / "chunks.jsonl")
        self._retriever: Retriever | LexicalRetriever | None = None
        self._client: LLMClient | None = None
        models = load_models(root / "configs" / "models.yaml")["models"]
        assert isinstance(models, dict)
        spec = models[self.settings.model_key]
        self.provider: Literal["gemini", "groq"] = spec["provider"]
        self.model_id: str = spec["model"]
        fb = models.get(self.settings.fallback_model_key or "")
        self.fallback: tuple[Literal["gemini", "groq"], str] | None = (
            (fb["provider"], fb["model"]) if fb else None
        )

    def complete(self, request: LLMRequest) -> LLMResponse:
        """The main model, or the fallback model if the main one fails (usually a rate limit)."""
        try:
            return traced_completion(self.client, request, fallback=False)
        except LLMError:
            if self.fallback is None:
                raise
            provider, model = self.fallback
            return traced_completion(
                self.client,
                request.model_copy(update={"provider": provider, "model": model}),
                fallback=True,
            )

    # -- lazy resources ---------------------------------------------------------------------
    @property
    def cache_dir(self) -> Path:
        return self.settings.cache_dir or self.root / ".cache" / "demo"

    @property
    def retriever(self) -> Retriever | LexicalRetriever:
        if self._retriever is None and self.settings.retriever == "lexical":
            self._retriever = LexicalRetriever(self.chunks)
        if self._retriever is None:
            model = MODELS[DEFAULT_MODEL]
            demo_dir = self.cache_dir / "embeddings"
            research = self.root / ".cache" / "embeddings" / f"{model.key}.npz"
            target = demo_dir / f"{model.key}.npz"
            if not target.exists() and research.exists():  # start from the research vectors
                demo_dir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(research, target)
            cache = EmbeddingCache(demo_dir, model)
            self._retriever = Retriever(
                self.chunks, SentenceTransformerEmbedder(model), cache, self.registry
            )
        return self._retriever

    @property
    def client(self) -> LLMClient:
        if self._client is None:
            import os

            config = load_models(self.root / "configs" / "models.yaml")
            rpm = config["requests_per_minute"]
            assert isinstance(rpm, dict)
            env = read_env_file(self.root / ".env")
            keys = {p: os.environ.get(v) or env.get(v, "") for p, v in KEY_VARS.items()}
            self._client = LLMClient(
                _DemoCache(),
                keys,
                {str(k): int(v) for k, v in rpm.items()},
                max_attempts=1,
                sleep=_fail_on_backoff,
            )
        return self._client

    # -- public API ---------------------------------------------------------------------------
    def scheme_name(self, scheme: str) -> str:
        s = self.registry.get(scheme)
        return s.name if s else scheme

    def date_status(self, scheme: str, version: str) -> tuple[str, str | None]:
        """("provisional", note) when the registry says the version's dates are unchecked."""
        s = self.registry.get(scheme)
        try:
            note = s.version(version).notes if s else None
        except KeyError:
            note = None
        if note and any(m in note.lower() for m in PROVISIONAL_MARKERS):
            return "provisional", note
        return "confirmed", None

    def schemes(self, today: date | None = None) -> list[dict[str, Any]]:
        day = today or datetime.now(IST).date()
        return [
            {
                "id": sid,
                "name": s.name,
                "versions": [
                    {
                        "id": v.id,
                        "effective_from": _iso(v.effective_from),
                        "effective_to": _iso(v.effective_to),
                        "announced_on": _iso(v.announced_on),
                        "in_force": v.in_force_on(day),
                    }
                    for v in s.versions
                ],
            }
            for sid, s in self.registry.items()
        ]

    def search_query(self, question: str, language: Language) -> str:
        """The question in English for retrieval (passages are English; e5-base matches
        Hindi and Gujarati questions to English passages poorly). One cached LLM call."""
        if language == "en":
            return question
        request = LLMRequest(
            provider=self.provider,
            model=self.model_id,
            system=TRANSLATE_SYSTEM,
            prompt=question,
            temperature=0.0,
            max_tokens=1024,
            purpose="demo-translate",
        )
        text = self.complete(request).text.strip().strip('"').splitlines()
        return text[0].strip() if text and text[0].strip() else question

    def retrieve(
        self, query: str, as_of: date, question: str = ""
    ) -> tuple[list[Chunk], list[Chunk]]:
        """(passages in force on ``as_of``, other-version chunks of the same scheme).

        The scheme is picked first (by name if the question names one, else by summed
        similarity), and the passages come from that scheme only, so one answer never mixes two
        schemes' rules.
        """
        lang = self.settings.doc_language
        pool = self.retriever.search(
            query, self.settings.k_conflicts, Filters(language=lang, as_of=as_of)
        )
        picked = pick_scheme(pool, question, query)
        if picked is None:
            return [], []
        scheme = frozenset({picked})
        flt = Filters(language=lang, as_of=as_of, schemes=scheme)
        shown = [h.chunk for h in self.retriever.search(query, self.settings.k, flt)]
        wider = self.retriever.search(
            query, self.settings.k_conflicts, Filters(language=lang, schemes=scheme)
        )
        others = [h.chunk for h in wider if not _in_force(h.chunk, as_of)]
        return shown, others

    def ask(self, question: str, language: Language, as_of: date | None = None) -> dict[str, Any]:
        day = as_of or datetime.now(IST).date()
        question = question.strip()
        started = time.monotonic()
        query = self.search_query(question, language)
        with stage("retrieval"):
            shown, others = self.retrieve(query, day, question)
        warnings: list[str] = []
        m = MESSAGES[language]
        model_used = self.model_id
        if not shown:
            answer, cached = m["no_passage"], False
        else:
            request = LLMRequest(
                provider=self.provider,
                model=self.model_id,
                system=system_for("M-a1", day),
                prompt=PROMPT.format(
                    passages=format_passages(shown, show_dates=True),
                    question=question,
                    language_name=LANGUAGE_NAMES[language],
                ),
                temperature=0.0,
                max_tokens=self.settings.max_tokens,
                purpose="demo",
            )
            response = self.complete(request)
            model_used = response.model
            answer = normalise_markers(response.text.strip()).replace("**", "")
            cached = response.cached

        # The prompt asks the model to mark a decline with a fixed token, which is more reliable
        # than matching wording in three languages; the phrase list is a fallback.
        answer_marked_declined = answer.lstrip().upper().startswith(NO_ANSWER_TOKEN)
        says_no = answer_marked_declined or any(h in answer.lower() for h in NO_ANSWER_HINTS)
        if answer_marked_declined:
            answer = answer.lstrip()[len(NO_ANSWER_TOKEN) :].lstrip(" :").strip()
        with stage("validation"):
            report = validate(answer, [c.text for c in shown], says_no_answer=says_no)
        if report.invalid_markers:
            warnings.append(m["invalid_marker"])
        if report.uncited:
            warnings.append(m["uncited"])
        unverified = [n.value for n in report.numbers if not n.verified]
        if unverified:
            warnings.append(m["unverified"].format(values=", ".join(unverified)))

        cited = report.cited or []
        # A declined answer has no rule version, sources or change flags to show: listing the
        # scheme the router fell back to would suggest the answer came from it.
        # A reply that says the premise is unsupported but states figures from the passages is a
        # correction, not a decline, even when the model forgot to cite: keep its sources so the
        # missing citations show as a warning instead of hiding the evidence.
        figures = extract_numbers(strip_markers(answer))
        # The v2 release conflates two limits. See docs/kcc-adjudication.md.
        disputed = bool(
            shown
            and shown[0].scheme == "kcc-miss"
            and shown[0].version == "v2"
            and 500_000 in figures
        )
        declined = (
            not shown
            or disputed
            or answer_marked_declined
            or (says_no and not cited and not figures)
        )
        if declined:
            # Provider refusals can switch languages or repeat unsupported figures.
            answer = m["decline"]
            if disputed:
                warnings = [m["kcc_conflict"]]
            elif shown:
                warnings = [m["not_covered"].format(n=len(self.registry))]
            else:
                warnings = [m["no_passage"]]
            cited = []
            report = validate(answer, [], says_no_answer=True)
            shown, others = [], []
        with stage("validation"):
            issues = (
                qualifier_issues(
                    shown[0].scheme, shown[0].version, question, answer, [c.text for c in shown]
                )
                if shown
                else []
            )
        warnings.extend(m[issue] for issue in issues)
        citations = [self._citation(i, shown[i - 1], day) for i in range(1, len(shown) + 1)]
        used = [shown[i - 1] for i in cited]
        rule_versions: list[dict[str, Any]] = []
        for c in used:
            entry = {
                "scheme": c.scheme,
                "scheme_name": self.scheme_name(c.scheme),
                "version": c.version,
                "effective_from": _iso(c.effective_from),
                "effective_to": _iso(c.effective_to),
            }
            status, note = self.date_status(c.scheme, c.version)
            entry |= {"date_status": status, "date_note": note}
            if entry not in rule_versions:
                rule_versions.append(entry)
        provisional = [
            f"{v['scheme_name']} {v['version']}"
            for v in rule_versions
            if v["date_status"] == "provisional"
        ]
        if provisional:
            warnings.append(m["provisional"].format(versions=", ".join(provisional)))
        return {
            "answer": answer,
            "declined": declined,
            "language": language,
            "as_of": day.isoformat(),
            "search_query": query,
            "model": model_used,
            "cached": cached,
            "latency_ms": round((time.monotonic() - started) * 1000),
            "citations": citations,
            "rule_versions": rule_versions,
            "conflicts": self._conflicts(others, shown, day, language),
            "checks": {
                "citations_valid": report.citations_valid,
                "uncited": report.uncited,
                "invalid_markers": report.invalid_markers,
                "qualifier_issues": issues,
                "qualifier_references": [review_reference(issue, day) for issue in issues],
                "numbers": [
                    {"value": n.value, "verified": n.verified, "cited_in": n.cited_in}
                    for n in report.numbers
                ],
            },
            "warnings": warnings,
        }

    # -- helpers --------------------------------------------------------------------------------
    def _citation(self, n: int, c: Chunk, day: date) -> dict[str, Any]:
        return {
            "id": n,
            "chunk_id": c.chunk_id,
            "scheme": c.scheme,
            "scheme_name": self.scheme_name(c.scheme),
            "version": c.version,
            "effective_from": _iso(c.effective_from),
            "effective_to": _iso(c.effective_to),
            "in_force": _in_force(c, day),
            "date_status": self.date_status(c.scheme, c.version)[0],
            "title": c.title,
            "source_url": c.source_url,
            "posted_on": c.posted_on.isoformat(),
            "ministry": c.ministry,
            "excerpt": _excerpt(c.text),
        }

    def _conflicts(
        self, others: list[Chunk], shown: list[Chunk], day: date, language: Language = "en"
    ) -> list[dict[str, Any]]:
        m = MESSAGES[language]
        current = {c.scheme: c.version for c in shown}
        out: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for c in others:
            key = (c.scheme, c.version)
            if key in seen or c.version == current.get(c.scheme):
                continue
            seen.add(key)
            if c.effective_to is not None and c.effective_to < day:
                note = m["older"].format(
                    v=c.version,
                    end=c.effective_to.isoformat(),
                    day=day.isoformat(),
                    cur=current.get(c.scheme, "?"),
                )
            else:
                start = c.effective_from.isoformat() if c.effective_from else "a later date"
                note = m["newer"].format(v=c.version, start=start)
            out.append(
                {
                    "scheme": c.scheme,
                    "scheme_name": self.scheme_name(c.scheme),
                    "superseded_version": c.version,
                    "effective_from": _iso(c.effective_from),
                    "effective_to": _iso(c.effective_to),
                    "title": c.title,
                    "source_url": c.source_url,
                    "excerpt": _excerpt(c.text, 280),
                    "note": note,
                }
            )
        return out

    def examples(self) -> dict[str, list[str]]:
        """Example questions from the dev split only (the test split stays sealed), one per
        scheme so the chips show the range of schemes covered."""
        from policydrift.bench.split import load_items

        out: dict[str, list[str]] = {"en": [], "hi": [], "gu": []}
        seen: set[str] = set()
        for item in load_items(self.root, "dev", final=False):
            if item.style != "direct" or item.scheme in seen:
                continue
            seen.add(item.scheme)
            for lang in out:
                q = item.questions.get(lang)
                if q:
                    out[lang].append(q)
        return out
