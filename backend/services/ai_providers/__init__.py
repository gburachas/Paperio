"""AI Provider abstraction layer."""
from typing import Optional
from .base import AIProvider
from .openai_provider import OpenAIProvider
from .claude_provider import ClaudeProvider
from .google_provider import GoogleProvider
from .ollama_provider import OllamaProvider
from config import settings


async def get_ai_provider(
    provider_name: Optional[str] = None,
    model: Optional[str] = None
) -> AIProvider:
    """
    Get an AI provider instance.

    If provider_name is not specified, uses the default from settings.
    """
    # Get from database settings if available
    if provider_name is None:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from db import Setting

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        with Session() as session:
            provider_setting = session.query(Setting).filter(
                Setting.key == "active_provider"
            ).first()
            model_setting = session.query(Setting).filter(
                Setting.key == "active_model"
            ).first()

            provider_name = (
                provider_setting.value
                if provider_setting
                else settings.default_ai_provider
            )
            model = (
                model_setting.value
                if model_setting
                else settings.default_model
            )

    providers = {
        "openai": OpenAIProvider,
        "anthropic": ClaudeProvider,
        "google": GoogleProvider,
        "ollama": OllamaProvider,
    }

    if provider_name not in providers:
        raise ValueError(f"Unknown provider: {provider_name}")

    provider_class = providers[provider_name]
    return provider_class(model=model)


__all__ = [
    "AIProvider",
    "OpenAIProvider",
    "ClaudeProvider",
    "GoogleProvider",
    "OllamaProvider",
    "get_ai_provider",
]
