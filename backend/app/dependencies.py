"""FastAPI dependency providers for repositories and services."""

from functools import lru_cache

from fastapi import Depends

from app.config import Settings, get_settings
from app.repositories.chroma_repo import ChromaRepository
from app.repositories.sqlite_repo import SQLiteRepository
from app.services.analyzer import AnalyzerService
from app.services.ingestion import IngestionService
from app.services.llm_client import GeminiLLMClient, LLMClient, OpenAILLMClient
from app.services.rag_chat import RagChatService


@lru_cache(maxsize=1)
def _cached_sqlite_repo(sqlite_path: str) -> SQLiteRepository:
    return SQLiteRepository(sqlite_path=sqlite_path)


@lru_cache(maxsize=1)
def _cached_chroma_repo(chroma_path: str) -> ChromaRepository:
    return ChromaRepository(chroma_path=chroma_path)


@lru_cache(maxsize=2)
def _cached_llm_client(provider: str, api_key: str, chat_model: str, embedding_model: str) -> LLMClient:
    if provider == "gemini":
        return GeminiLLMClient(
            api_key=api_key,
            chat_model=chat_model,
            embedding_model=embedding_model,
        )
    return OpenAILLMClient(
        api_key=api_key,
        chat_model=chat_model,
        embedding_model=embedding_model,
    )


def get_sqlite_repo(settings: Settings = Depends(get_settings)) -> SQLiteRepository:
    """Provide SQLiteRepository singleton for configured DB path."""
    return _cached_sqlite_repo(settings.sqlite_path)


def get_chroma_repo(settings: Settings = Depends(get_settings)) -> ChromaRepository:
    """Provide ChromaRepository singleton for configured store path."""
    return _cached_chroma_repo(settings.chroma_path)


def get_llm_client(settings: Settings = Depends(get_settings)) -> LLMClient:
    """Provide configured LLMClient (Gemini or OpenAI)."""
    provider = settings.resolved_llm_provider
    if provider == "gemini":
        return _cached_llm_client(
            "gemini",
            settings.gemini_api_key,
            settings.gemini_chat_model,
            settings.gemini_embedding_model,
        )
    return _cached_llm_client(
        "openai",
        settings.openai_api_key,
        settings.chat_model,
        settings.embedding_model,
    )


def get_ingestion_service(
    settings: Settings = Depends(get_settings),
    sqlite_repo: SQLiteRepository = Depends(get_sqlite_repo),
    chroma_repo: ChromaRepository = Depends(get_chroma_repo),
    llm_client: LLMClient = Depends(get_llm_client),
) -> IngestionService:
    """Provide IngestionService."""
    return IngestionService(
        settings=settings,
        sqlite_repo=sqlite_repo,
        chroma_repo=chroma_repo,
        llm_client=llm_client,
    )


def get_analyzer_service(
    sqlite_repo: SQLiteRepository = Depends(get_sqlite_repo),
    llm_client: LLMClient = Depends(get_llm_client),
) -> AnalyzerService:
    """Provide AnalyzerService."""
    return AnalyzerService(sqlite_repo=sqlite_repo, llm_client=llm_client)


def get_rag_chat_service(
    sqlite_repo: SQLiteRepository = Depends(get_sqlite_repo),
    chroma_repo: ChromaRepository = Depends(get_chroma_repo),
    llm_client: LLMClient = Depends(get_llm_client),
) -> RagChatService:
    """Provide RagChatService."""
    return RagChatService(
        sqlite_repo=sqlite_repo,
        chroma_repo=chroma_repo,
        llm_client=llm_client,
    )
