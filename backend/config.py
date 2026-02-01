"""Configuration management for Paperio."""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # AI Provider API Keys
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    google_ai_api_key: Optional[str] = Field(default=None, alias="GOOGLE_AI_API_KEY")

    # Default AI Provider
    default_ai_provider: str = Field(default="anthropic", alias="DEFAULT_AI_PROVIDER")
    default_model: str = Field(default="claude-sonnet-4-20250514", alias="DEFAULT_MODEL")

    # Recursive Ingestion Settings
    max_depth: int = Field(default=3, alias="MAX_DEPTH")
    importance_threshold: int = Field(default=7, alias="IMPORTANCE_THRESHOLD")
    max_refs_per_paper: int = Field(default=5, alias="MAX_REFS_PER_PAPER")

    # Server Configuration
    host: str = Field(default="0.0.0.0", alias="HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")

    # Storage Paths
    data_dir: str = Field(default="/app/data", alias="DATA_DIR")
    sqlite_db: str = Field(default="/app/data/papers.db", alias="SQLITE_DB")

    # Optional Remote Services
    vectorstore_url: Optional[str] = Field(default=None, alias="VECTORSTORE_URL")
    embedding_service_url: Optional[str] = Field(default=None, alias="EMBEDDING_SERVICE_URL")
    ollama_url: str = Field(default="http://localhost:11434", alias="OLLAMA_URL")

    @property
    def papers_dir(self) -> str:
        return os.path.join(self.data_dir, "papers")

    @property
    def images_dir(self) -> str:
        return os.path.join(self.data_dir, "images")

    @property
    def summaries_dir(self) -> str:
        return os.path.join(self.data_dir, "summaries")

    def get_available_providers(self) -> list[str]:
        """Return list of providers with configured API keys."""
        providers = []
        if self.openai_api_key:
            providers.append("openai")
        if self.anthropic_api_key:
            providers.append("anthropic")
        if self.google_ai_api_key:
            providers.append("google")
        # Ollama is always available if URL is set
        providers.append("ollama")
        return providers

    class Config:
        env_file = ".env"
        extra = "ignore"


# Global settings instance
settings = Settings()
