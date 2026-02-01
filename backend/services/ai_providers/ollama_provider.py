"""Ollama local LLM provider implementation."""
from typing import Optional, List, AsyncIterator
import httpx

from .base import AIProvider
from config import settings


class OllamaProvider(AIProvider):
    """Ollama local LLM provider."""

    def __init__(self, model: Optional[str] = None):
        super().__init__(model or "llama3.2")
        self.base_url = settings.ollama_url

    @property
    def name(self) -> str:
        return "ollama"

    @property
    def supports_vision(self) -> bool:
        # Vision-capable Ollama models
        vision_models = ["llava", "bakllava", "moondream", "llama3.2-vision"]
        return any(vm in self.model.lower() for vm in vision_models)

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> str:
        """Generate text from a prompt."""
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": temperature
                    }
                },
                timeout=300.0
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")

    async def generate_text_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> AsyncIterator[str]:
        """Generate text with streaming response."""
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        async with httpx.AsyncClient() as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": True,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": temperature
                    }
                },
                timeout=300.0
            ) as response:
                async for line in response.aiter_lines():
                    if line:
                        import json
                        data = json.loads(line)
                        if "response" in data:
                            yield data["response"]

    async def describe_image(
        self,
        image_data: bytes,
        prompt: str = "Describe this image in detail, including any text, graphs, charts, or diagrams. If it's a scientific figure, explain what it shows.",
        mime_type: str = "image/png"
    ) -> str:
        """Describe an image using vision-capable Ollama model."""
        if not self.supports_vision:
            raise ValueError(f"Model {self.model} does not support vision")

        base64_image = self.encode_image(image_data)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": [base64_image],
                    "stream": False
                },
                timeout=300.0
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")

    async def get_available_models(self) -> List[str]:
        """Get list of available models from Ollama."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/api/tags",
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []
