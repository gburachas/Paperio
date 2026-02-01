"""OpenAI API provider implementation."""
from typing import Optional, List, AsyncIterator
from openai import AsyncOpenAI

from .base import AIProvider
from config import settings


class OpenAIProvider(AIProvider):
    """OpenAI API provider."""

    def __init__(self, model: Optional[str] = None):
        super().__init__(model or "gpt-4o")
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    @property
    def name(self) -> str:
        return "openai"

    @property
    def supports_vision(self) -> bool:
        # GPT-4 Vision models
        vision_models = ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-4-vision-preview"]
        return any(vm in self.model for vm in vision_models)

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> str:
        """Generate text from a prompt."""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature
        )

        return response.choices[0].message.content

    async def generate_text_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> AsyncIterator[str]:
        """Generate text with streaming response."""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def describe_image(
        self,
        image_data: bytes,
        prompt: str = "Describe this image in detail, including any text, graphs, charts, or diagrams. If it's a scientific figure, explain what it shows.",
        mime_type: str = "image/png"
    ) -> str:
        """Describe an image using GPT-4 Vision."""
        if not self.supports_vision:
            raise ValueError(f"Model {self.model} does not support vision")

        base64_image = self.encode_image(image_data)

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=1024
        )

        return response.choices[0].message.content

    async def get_available_models(self) -> List[str]:
        """Get list of available models."""
        return [
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4-turbo",
            "gpt-4",
            "gpt-3.5-turbo"
        ]
