"""Anthropic Claude API provider implementation."""
from typing import Optional, List, AsyncIterator
from anthropic import AsyncAnthropic

from .base import AIProvider
from config import settings


class ClaudeProvider(AIProvider):
    """Anthropic Claude API provider."""

    def __init__(self, model: Optional[str] = None):
        super().__init__(model or "claude-sonnet-4-20250514")
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    @property
    def name(self) -> str:
        return "anthropic"

    @property
    def supports_vision(self) -> bool:
        # All Claude 3+ models support vision
        return "claude-3" in self.model or "claude-sonnet-4" in self.model or "claude-opus-4" in self.model

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> str:
        """Generate text from a prompt."""
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}]
        }

        if system_prompt:
            kwargs["system"] = system_prompt

        response = await self.client.messages.create(**kwargs)

        return response.content[0].text

    async def generate_text_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> AsyncIterator[str]:
        """Generate text with streaming response."""
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}]
        }

        if system_prompt:
            kwargs["system"] = system_prompt

        async with self.client.messages.stream(**kwargs) as stream:
            async for text in stream.text_stream:
                yield text

    async def describe_image(
        self,
        image_data: bytes,
        prompt: str = "Describe this image in detail, including any text, graphs, charts, or diagrams. If it's a scientific figure, explain what it shows.",
        mime_type: str = "image/png"
    ) -> str:
        """Describe an image using Claude Vision."""
        if not self.supports_vision:
            raise ValueError(f"Model {self.model} does not support vision")

        base64_image = self.encode_image(image_data)

        response = await self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": mime_type,
                                "data": base64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        )

        return response.content[0].text

    async def get_available_models(self) -> List[str]:
        """Get list of available models."""
        return [
            "claude-opus-4-20250514",
            "claude-sonnet-4-20250514",
            "claude-3-5-haiku-20241022",
            "claude-3-5-sonnet-20241022",
            "claude-3-opus-20240229",
            "claude-3-haiku-20240307"
        ]
