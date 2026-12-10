"""Swappable LLM and embeddings client interface with OpenAI and Gemini implementations."""

from dataclasses import dataclass
import logging
import time
from typing import Callable, Protocol, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types
from openai import OpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.exceptions import ConfigurationError, ExternalServiceError
from app.services.chunker import estimate_tokens

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)
R = TypeVar("R")

_TRANSIENT_HTTP_CODES = frozenset({429, 502, 503, 504})
_MAX_TRANSIENT_ATTEMPTS = 3
_RETRY_BACKOFF_SECONDS = (1.0, 2.5)

# Pricing per 1M tokens in USD
_MODEL_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "text-embedding-3-small": (0.02, 0.0),
    "text-embedding-3-large": (0.13, 0.0),
    "gemini-3.6-flash": (0.15, 0.60),
    "gemini-3.5-flash-lite": (0.10, 0.40),
    "gemini-3.5-flash": (0.15, 0.60),
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-embedding-001": (0.0, 0.0),
}


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int = 0) -> float:
    """Estimate USD inference cost from model pricing table."""
    input_rate, output_rate = _MODEL_PRICING_PER_1M.get(model, (0.15, 0.60))
    cost = (prompt_tokens / 1_000_000) * input_rate + (completion_tokens / 1_000_000) * output_rate
    return round(cost, 6)


@dataclass(frozen=True)
class StructuredLLMResult:
    """Structured LLM output alongside token usage and cost."""

    parsed: BaseModel
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float


@dataclass(frozen=True)
class EmbeddingBatchResult:
    """Embedding vectors alongside token usage and cost."""

    embeddings: list[list[float]]
    total_tokens: int
    estimated_cost_usd: float


class LLMClient(Protocol):
    """Protocol allowing OpenAI, Gemini, or test/mocked LLM implementations to be swapped."""

    def parse_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
    ) -> StructuredLLMResult: ...

    def embed_texts(self, texts: list[str]) -> EmbeddingBatchResult: ...


class OpenAILLMClient:
    """OpenAI API implementation for structured outputs and embeddings."""

    def __init__(self, api_key: str, chat_model: str, embedding_model: str) -> None:
        self._api_key = api_key.strip()
        self._chat_model = chat_model
        self._embedding_model = embedding_model
        self._client: OpenAI | None = OpenAI(api_key=self._api_key) if self._api_key else None

    def _require_client(self) -> OpenAI:
        if not self._api_key or self._api_key == "sk-your-openai-api-key-here" or self._client is None:
            raise ConfigurationError(
                "OPENAI_API_KEY is not configured. Set a valid key in .env to run LLM or embedding operations."
            )
        return self._client

    def parse_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
    ) -> StructuredLLMResult:
        """Execute a structured chat completion returning a validated Pydantic model."""
        client = self._require_client()

        def _call():
            return client.beta.chat.completions.parse(
                model=self._chat_model,
                temperature=0.1,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format=response_model,
            )

        completion = _run_with_transient_retry(
            _call,
            provider="OpenAI",
            model=self._chat_model,
            get_status_code=lambda exc: getattr(exc, "status_code", None) if isinstance(exc, OpenAIError) else None,
        )

        choice = completion.choices[0] if completion.choices else None
        if choice is None or choice.message is None:
            raise ExternalServiceError("OpenAI returned an empty completion response.")

        if getattr(choice.message, "refusal", None):
            raise ExternalServiceError(f"OpenAI refused the structured request: {choice.message.refusal}")

        parsed = choice.message.parsed
        if parsed is None:
            raise ExternalServiceError("OpenAI failed to produce a valid structured output.")

        usage = completion.usage
        prompt_tokens = int(usage.prompt_tokens) if usage else 0
        completion_tokens = int(usage.completion_tokens) if usage else 0
        cost = estimate_cost_usd(self._chat_model, prompt_tokens, completion_tokens)
        return StructuredLLMResult(
            parsed=parsed,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=cost,
        )

    def embed_texts(self, texts: list[str]) -> EmbeddingBatchResult:
        """Generate dense vector embeddings for a batch of text strings."""
        if not texts:
            return EmbeddingBatchResult(embeddings=[], total_tokens=0, estimated_cost_usd=0.0)

        client = self._require_client()

        def _call():
            return client.embeddings.create(
                model=self._embedding_model,
                input=texts,
            )

        response = _run_with_transient_retry(
            _call,
            provider="OpenAI",
            model=self._embedding_model,
            get_status_code=lambda exc: getattr(exc, "status_code", None) if isinstance(exc, OpenAIError) else None,
        )

        ordered = sorted(response.data, key=lambda item: item.index)
        vectors = [list(item.embedding) for item in ordered]
        total_tokens = int(response.usage.total_tokens) if response.usage else 0
        cost = estimate_cost_usd(self._embedding_model, total_tokens, 0)
        return EmbeddingBatchResult(
            embeddings=vectors,
            total_tokens=total_tokens,
            estimated_cost_usd=cost,
        )


def _run_with_transient_retry(
    operation: Callable[[], R],
    *,
    provider: str,
    model: str,
    get_status_code: Callable[[Exception], int | None],
) -> R:
    """Retry transient 429/502/503/504 upstream errors with bounded backoff; raise ExternalServiceError otherwise."""
    for attempt in range(1, _MAX_TRANSIENT_ATTEMPTS + 1):
        try:
            return operation()
        except ExternalServiceError:
            raise
        except Exception as exc:
            code = get_status_code(exc)
            if code in _TRANSIENT_HTTP_CODES and attempt < _MAX_TRANSIENT_ATTEMPTS:
                delay = _RETRY_BACKOFF_SECONDS[attempt - 1]
                logger.warning(
                    "Transient upstream LLM error, retrying",
                    extra={
                        "event": "llm_transient_retry",
                        "provider": provider,
                        "model": model,
                        "attempt": attempt,
                        "status_code": code,
                        "backoff_seconds": delay,
                    },
                )
                time.sleep(delay)
                continue

            mapped_status = code if code in {429, 502, 503, 504} else 502
            raise ExternalServiceError(
                f"{provider} request failed ({model}): {exc}",
                status_code=mapped_status,
            ) from exc

    raise ExternalServiceError(f"{provider} request failed after retries ({model}).", status_code=503)


class GeminiLLMClient:
    """Google Gemini API implementation using the google-genai SDK."""

    def __init__(self, api_key: str, chat_model: str, embedding_model: str) -> None:
        self._api_key = api_key.strip()
        self._chat_model = chat_model
        self._embedding_model = embedding_model
        self._client: genai.Client | None = (
            genai.Client(api_key=self._api_key)
            if self._api_key and self._api_key != "your-gemini-api-key-here"
            else None
        )

    def _require_client(self) -> genai.Client:
        if self._client is None:
            raise ConfigurationError(
                "GEMINI_API_KEY is not configured. Set a valid key in .env to run Gemini operations."
            )
        return self._client

    def parse_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
    ) -> StructuredLLMResult:
        """Execute a structured Gemini generation returning a validated Pydantic model."""
        client = self._require_client()

        def _call():
            return client.models.generate_content(
                model=self._chat_model,
                contents=user_prompt,
                config=genai_types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.1,
                    response_mime_type="application/json",
                    response_schema=response_model,
                ),
            )

        response = _run_with_transient_retry(
            _call,
            provider="Gemini",
            model=self._chat_model,
            get_status_code=lambda exc: getattr(exc, "code", None) if isinstance(exc, genai_errors.APIError) else None,
        )

        try:
            if response.parsed is not None:
                parsed = response_model.model_validate(response.parsed)
            elif response.text:
                parsed = response_model.model_validate_json(response.text)
            else:
                raise ExternalServiceError("Gemini returned an empty structured response.")
        except ValidationError as exc:
            raise ExternalServiceError(f"Gemini output failed schema validation: {exc}") from exc

        usage = getattr(response, "usage_metadata", None)
        prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        completion_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
        cost = estimate_cost_usd(self._chat_model, prompt_tokens, completion_tokens)
        return StructuredLLMResult(
            parsed=parsed,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=cost,
        )

    def embed_texts(self, texts: list[str]) -> EmbeddingBatchResult:
        """Generate dense vector embeddings using Gemini embedding model."""
        if not texts:
            return EmbeddingBatchResult(embeddings=[], total_tokens=0, estimated_cost_usd=0.0)

        client = self._require_client()

        def _call():
            return client.models.embed_content(
                model=self._embedding_model,
                contents=texts,
                config=genai_types.EmbedContentConfig(output_dimensionality=768),
            )

        response = _run_with_transient_retry(
            _call,
            provider="Gemini",
            model=self._embedding_model,
            get_status_code=lambda exc: getattr(exc, "code", None) if isinstance(exc, genai_errors.APIError) else None,
        )

        embeddings = [list(item.values or []) for item in (response.embeddings or [])]
        if len(embeddings) != len(texts):
            raise ExternalServiceError("Gemini embeddings response count did not match input texts.")

        total_tokens = sum(estimate_tokens(t) for t in texts)
        cost = estimate_cost_usd(self._embedding_model, total_tokens, 0)
        return EmbeddingBatchResult(
            embeddings=embeddings,
            total_tokens=total_tokens,
            estimated_cost_usd=cost,
        )


def create_llm_client(settings: Settings) -> LLMClient:
    """Instantiate the configured LLMClient (Gemini or OpenAI)."""
    if settings.resolved_llm_provider == "gemini":
        return GeminiLLMClient(
            api_key=settings.gemini_api_key,
            chat_model=settings.gemini_chat_model,
            embedding_model=settings.gemini_embedding_model,
        )
    return OpenAILLMClient(
        api_key=settings.openai_api_key,
        chat_model=settings.chat_model,
        embedding_model=settings.embedding_model,
    )
