"""Offline release checks for the public demo service and HTTP API."""

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from api.main import app
from policydrift.demo import DemoService, DemoSettings
from policydrift.demo import service as demo


@pytest.fixture
def service(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> DemoService:
    monkeypatch.setattr(demo, "read_env_file", lambda path: {})
    monkeypatch.setattr(demo, "KEY_VARS", {"groq": "TEST_DEMO_PROVIDER"})
    monkeypatch.setenv("TEST_DEMO_PROVIDER", "stub")
    monkeypatch.setattr(demo, "load_chunks", lambda path: [])
    return DemoService(
        Path(__file__).resolve().parents[1], DemoSettings(cache_dir=tmp_path, retriever="lexical")
    )


def test_translations_are_reused_without_persisting_user_data(
    service: DemoService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = 0

    def translate(*args: object, **kwargs: object) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"choices": [{"message": {"content": "private reply"}}]})

    monkeypatch.setattr(httpx.Client, "post", translate)
    for _ in range(2):
        assert service.search_query("private question", "hi") == "private reply"
    assert calls == 1
    assert not list(tmp_path.iterdir())


def test_rate_limit_switches_models_without_retrying_the_busy_model(
    service: DemoService, monkeypatch: pytest.MonkeyPatch
) -> None:
    models: list[str] = []

    def reply(
        client: httpx.Client, url: str, *, headers: object, json: dict[str, str]
    ) -> httpx.Response:
        models.append(json["model"])
        if len(models) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "translation"}}]})

    monkeypatch.setattr(httpx.Client, "post", reply)
    assert service.search_query("question", "gu") == "translation"
    assert service.fallback is not None
    assert models == [service.model_id, service.fallback[1]]


def test_invalid_ask_does_not_reflect_private_input(capsys: pytest.CaptureFixture[str]) -> None:
    marker = "private-question"
    response = TestClient(app).post("/api/ask", json={"question": marker * 40})
    assert response.status_code == 422
    assert response.headers["x-request-id"]
    assert marker not in capsys.readouterr().out
    assert marker not in response.text
