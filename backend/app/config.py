"""Application configuration loaded from environment variables and .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration settings."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: Literal["auto", "openai", "gemini"] = "auto"
    openai_api_key: str = ""
    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-001"

    sqlite_path: str = "./data/career.db"
    chroma_path: str = "./data/chroma"
    max_upload_mb: int = 5
    cors_origins: str = "http://localhost:5173"
    log_level: str = "INFO"
    sample_data_dir: str = ""

    @property
    def has_valid_gemini_key(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key and key != "your-gemini-api-key-here")

    @property
    def has_valid_openai_key(self) -> bool:
        key = self.openai_api_key.strip()
        return bool(key and key != "sk-your-openai-api-key-here")

    @property
    def resolved_llm_provider(self) -> Literal["openai", "gemini"]:
        """Resolve active LLM provider from explicit setting or configured API keys."""
        if self.llm_provider == "gemini":
            return "gemini"
        if self.llm_provider == "openai":
            return "openai"
        if self.has_valid_gemini_key:
            return "gemini"
        return "openai"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def resolve_sample_data_dir(self) -> Path:
        """Resolve sample_data directory from explicit setting or standard repo/container paths."""
        if self.sample_data_dir:
            return Path(self.sample_data_dir)
        candidates = [
            Path("sample_data"),
            Path("../sample_data"),
            Path("/app/sample_data"),
        ]
        for candidate in candidates:
            if candidate.exists() and candidate.is_dir():
                return candidate
        return Path("../sample_data")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
