"""Settings and AI provider configuration endpoints."""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from db import get_db, Setting
from config import settings


router = APIRouter()


class ActiveProviderRequest(BaseModel):
    """Request for setting active provider."""
    provider: str
    model: str


class ProviderInfo(BaseModel):
    """Provider information."""
    name: str
    available: bool
    models: List[str]


# Model lists for each provider
PROVIDER_MODELS = {
    "openai": [
        "gpt-4o",
        "gpt-4o-mini",
        "gpt-4-turbo",
        "gpt-4",
        "gpt-3.5-turbo"
    ],
    "anthropic": [
        "claude-opus-4-20250514",
        "claude-sonnet-4-20250514",
        "claude-3-5-haiku-20241022",
        "claude-3-5-sonnet-20241022",
        "claude-3-opus-20240229",
        "claude-3-haiku-20240307"
    ],
    "google": [
        "gemini-1.5-pro",
        "gemini-1.5-flash",
        "gemini-1.0-pro",
        "gemini-2.0-flash-exp"
    ],
    "ollama": []  # Will be populated dynamically
}


@router.get("/providers")
async def list_providers():
    """List all available AI providers."""
    available = settings.get_available_providers()

    return [
        {
            "name": "openai",
            "display_name": "OpenAI",
            "available": "openai" in available,
            "models": PROVIDER_MODELS["openai"]
        },
        {
            "name": "anthropic",
            "display_name": "Anthropic (Claude)",
            "available": "anthropic" in available,
            "models": PROVIDER_MODELS["anthropic"]
        },
        {
            "name": "google",
            "display_name": "Google AI Studio",
            "available": "google" in available,
            "models": PROVIDER_MODELS["google"]
        },
        {
            "name": "ollama",
            "display_name": "Ollama (Local)",
            "available": "ollama" in available,
            "models": await get_ollama_models()
        }
    ]


async def get_ollama_models() -> List[str]:
    """Get available Ollama models."""
    import httpx

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.ollama_url}/api/tags",
                timeout=5.0
            )
            if response.status_code == 200:
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
    except Exception:
        pass
    return []


@router.get("/models/{provider}")
async def get_models(provider: str):
    """Get available models for a provider."""
    if provider == "ollama":
        models = await get_ollama_models()
        return {"provider": provider, "models": models}

    if provider not in PROVIDER_MODELS:
        raise HTTPException(status_code=404, detail=f"Unknown provider: {provider}")

    return {"provider": provider, "models": PROVIDER_MODELS[provider]}


@router.get("/active")
async def get_active_settings(db: AsyncSession = Depends(get_db)):
    """Get current active provider and model."""
    result = await db.execute(
        select(Setting).filter(Setting.key == "active_provider")
    )
    provider_setting = result.scalar_one_or_none()

    result = await db.execute(
        select(Setting).filter(Setting.key == "active_model")
    )
    model_setting = result.scalar_one_or_none()

    return {
        "provider": provider_setting.value if provider_setting else settings.default_ai_provider,
        "model": model_setting.value if model_setting else settings.default_model
    }


@router.put("/active")
async def set_active_provider(
    request: ActiveProviderRequest,
    db: AsyncSession = Depends(get_db)
):
    """Set the active AI provider and model."""
    # Validate provider
    valid_providers = ["openai", "anthropic", "google", "ollama"]
    if request.provider not in valid_providers:
        raise HTTPException(status_code=400, detail=f"Invalid provider: {request.provider}")

    # Update or create settings
    result = await db.execute(
        select(Setting).filter(Setting.key == "active_provider")
    )
    provider_setting = result.scalar_one_or_none()

    if provider_setting:
        provider_setting.value = request.provider
    else:
        db.add(Setting(key="active_provider", value=request.provider))

    result = await db.execute(
        select(Setting).filter(Setting.key == "active_model")
    )
    model_setting = result.scalar_one_or_none()

    if model_setting:
        model_setting.value = request.model
    else:
        db.add(Setting(key="active_model", value=request.model))

    await db.commit()

    return {
        "message": "Active provider updated",
        "provider": request.provider,
        "model": request.model
    }


@router.get("/ingestion")
async def get_ingestion_settings(db: AsyncSession = Depends(get_db)):
    """Get ingestion settings."""
    return {
        "max_depth": settings.max_depth,
        "importance_threshold": settings.importance_threshold,
        "max_refs_per_paper": settings.max_refs_per_paper
    }


@router.put("/ingestion")
async def update_ingestion_settings(
    max_depth: Optional[int] = None,
    importance_threshold: Optional[float] = None,
    max_refs_per_paper: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """Update ingestion settings (stored in database, not env)."""
    updates = {}

    if max_depth is not None:
        updates["max_depth"] = max_depth
    if importance_threshold is not None:
        updates["importance_threshold"] = importance_threshold
    if max_refs_per_paper is not None:
        updates["max_refs_per_paper"] = max_refs_per_paper

    for key, value in updates.items():
        result = await db.execute(select(Setting).filter(Setting.key == key))
        setting = result.scalar_one_or_none()

        if setting:
            setting.value = value
        else:
            db.add(Setting(key=key, value=value))

    await db.commit()

    return {"message": "Settings updated", "updates": updates}
