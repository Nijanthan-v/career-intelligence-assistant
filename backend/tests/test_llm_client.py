"""Unit tests for LLM provider selection and configuration error handling."""

import pytest

from app.config import Settings
from app.exceptions import ConfigurationError, ExternalServiceError
from app.schemas import ChatLLMOutput
from app.services.llm_client import (
    GeminiLLMClient,
    OpenAILLMClient,
    _run_with_transient_retry,
    create_llm_client,
)


def test_provider_resolution_auto_selects_gemini_when_configured() -> None:
    settings = Settings(
        llm_provider="auto",
        openai_api_key="",
        gemini_api_key="AIzaSyDummyGeminiKeyForUnitTest",
    )
    client = create_llm_client(settings)
    assert isinstance(client, GeminiLLMClient)


def test_provider_resolution_explicit_openai_overrides_gemini() -> None:
    settings = Settings(
        llm_provider="openai",
        openai_api_key="sk-dummy-openai-key",
        gemini_api_key="AIzaSyDummyGeminiKeyForUnitTest",
    )
    client = create_llm_client(settings)
    assert isinstance(client, OpenAILLMClient)


def test_gemini_client_raises_configuration_error_when_key_missing() -> None:
    client = GeminiLLMClient(
        api_key="",
        chat_model="gemini-3.5-flash-lite",
        embedding_model="gemini-embedding-001",
    )
    with pytest.raises(ConfigurationError):
        client.parse_structured(
            system_prompt="sys",
            user_prompt="usr",
            response_model=ChatLLMOutput,
        )


def test_transient_retry_recovers_on_subsequent_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.llm_client.time.sleep", lambda _s: None)
    attempts = {"count": 0}

    class DummyTransientError(Exception):
        def __init__(self, code: int) -> None:
            self.code = code

    def flaky() -> str:
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise DummyTransientError(503)
        return "ok"

    result = _run_with_transient_retry(
        flaky,
        provider="Gemini",
        model="gemini-3.5-flash-lite",
        get_status_code=lambda exc: getattr(exc, "code", None),
    )
    assert result == "ok"
    assert attempts["count"] == 2


def test_transient_retry_raises_503_after_max_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.llm_client.time.sleep", lambda _s: None)

    class DummyTransientError(Exception):
        def __init__(self, code: int) -> None:
            self.code = code

    def always_unavailable() -> str:
        raise DummyTransientError(503)

    with pytest.raises(ExternalServiceError) as exc_info:
        _run_with_transient_retry(
            always_unavailable,
            provider="Gemini",
            model="gemini-3.5-flash-lite",
            get_status_code=lambda exc: getattr(exc, "code", None),
        )
    assert exc_info.value.status_code == 503

