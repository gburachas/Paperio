"""Remote services configuration endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import httpx

from db import get_db, Setting
from config import settings


router = APIRouter()


class VectorStoreConfig(BaseModel):
    """Vector store configuration."""
    url: str
    api_key: Optional[str] = None
    collection_name: str = "paperio"


class EmbeddingServiceConfig(BaseModel):
    """Embedding service configuration."""
    url: str
    api_key: Optional[str] = None
    model: Optional[str] = None


class OllamaConfig(BaseModel):
    """Ollama configuration."""
    url: str


class ServiceStatus(BaseModel):
    """Service status response."""
    name: str
    configured: bool
    url: Optional[str]
    status: str  # connected, disconnected, error


@router.get("")
async def list_services(db: AsyncSession = Depends(get_db)):
    """List all configured remote services and their status."""
    services_list = []

    # Check vectorstore
    result = await db.execute(select(Setting).filter(Setting.key == "vectorstore_config"))
    vs_setting = result.scalar_one_or_none()
    vs_status = await check_service_status(
        vs_setting.value.get("url") if vs_setting else settings.vectorstore_url,
        "/health"
    )
    services_list.append({
        "name": "vectorstore",
        "display_name": "Vector Store",
        "configured": vs_setting is not None or bool(settings.vectorstore_url),
        "url": vs_setting.value.get("url") if vs_setting else settings.vectorstore_url,
        "status": vs_status
    })

    # Check embedding service
    result = await db.execute(select(Setting).filter(Setting.key == "embedding_config"))
    emb_setting = result.scalar_one_or_none()
    emb_status = await check_service_status(
        emb_setting.value.get("url") if emb_setting else settings.embedding_service_url,
        "/health"
    )
    services_list.append({
        "name": "embeddings",
        "display_name": "Embedding Service",
        "configured": emb_setting is not None or bool(settings.embedding_service_url),
        "url": emb_setting.value.get("url") if emb_setting else settings.embedding_service_url,
        "status": emb_status
    })

    # Check Ollama
    result = await db.execute(select(Setting).filter(Setting.key == "ollama_config"))
    ollama_setting = result.scalar_one_or_none()
    ollama_url = ollama_setting.value.get("url") if ollama_setting else settings.ollama_url
    ollama_status = await check_service_status(ollama_url, "/api/tags")
    services_list.append({
        "name": "ollama",
        "display_name": "Ollama (Local LLM)",
        "configured": True,  # Always configured with default
        "url": ollama_url,
        "status": ollama_status
    })

    return services_list


async def check_service_status(url: Optional[str], health_path: str) -> str:
    """Check if a service is reachable."""
    if not url:
        return "not_configured"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{url.rstrip('/')}{health_path}", timeout=5.0)
            if response.status_code < 400:
                return "connected"
            return "error"
    except httpx.ConnectError:
        return "disconnected"
    except Exception:
        return "error"


@router.post("/vectorstore")
async def configure_vectorstore(
    config: VectorStoreConfig,
    db: AsyncSession = Depends(get_db)
):
    """Configure vector store service."""
    # Test connection
    status = await check_service_status(config.url, "/health")
    if status not in ["connected", "error"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot connect to vector store at {config.url}"
        )

    # Save configuration
    result = await db.execute(select(Setting).filter(Setting.key == "vectorstore_config"))
    setting = result.scalar_one_or_none()

    config_dict = {
        "url": config.url,
        "api_key": config.api_key,
        "collection_name": config.collection_name
    }

    if setting:
        setting.value = config_dict
    else:
        db.add(Setting(key="vectorstore_config", value=config_dict))

    await db.commit()

    return {"message": "Vector store configured", "status": status}


@router.post("/embeddings")
async def configure_embeddings(
    config: EmbeddingServiceConfig,
    db: AsyncSession = Depends(get_db)
):
    """Configure embedding service."""
    status = await check_service_status(config.url, "/health")
    if status not in ["connected", "error"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot connect to embedding service at {config.url}"
        )

    result = await db.execute(select(Setting).filter(Setting.key == "embedding_config"))
    setting = result.scalar_one_or_none()

    config_dict = {
        "url": config.url,
        "api_key": config.api_key,
        "model": config.model
    }

    if setting:
        setting.value = config_dict
    else:
        db.add(Setting(key="embedding_config", value=config_dict))

    await db.commit()

    return {"message": "Embedding service configured", "status": status}


@router.post("/ollama")
async def configure_ollama(
    config: OllamaConfig,
    db: AsyncSession = Depends(get_db)
):
    """Configure Ollama service."""
    status = await check_service_status(config.url, "/api/tags")
    if status == "disconnected":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot connect to Ollama at {config.url}"
        )

    result = await db.execute(select(Setting).filter(Setting.key == "ollama_config"))
    setting = result.scalar_one_or_none()

    config_dict = {"url": config.url}

    if setting:
        setting.value = config_dict
    else:
        db.add(Setting(key="ollama_config", value=config_dict))

    await db.commit()

    # Get available models
    models = []
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{config.url}/api/tags", timeout=5.0)
            if response.status_code == 200:
                data = response.json()
                models = [m["name"] for m in data.get("models", [])]
    except Exception:
        pass

    return {
        "message": "Ollama configured",
        "status": status,
        "available_models": models
    }


@router.delete("/vectorstore")
async def remove_vectorstore(db: AsyncSession = Depends(get_db)):
    """Remove vector store configuration."""
    result = await db.execute(select(Setting).filter(Setting.key == "vectorstore_config"))
    setting = result.scalar_one_or_none()

    if setting:
        await db.delete(setting)
        await db.commit()

    return {"message": "Vector store configuration removed"}


@router.delete("/embeddings")
async def remove_embeddings(db: AsyncSession = Depends(get_db)):
    """Remove embedding service configuration."""
    result = await db.execute(select(Setting).filter(Setting.key == "embedding_config"))
    setting = result.scalar_one_or_none()

    if setting:
        await db.delete(setting)
        await db.commit()

    return {"message": "Embedding service configuration removed"}
