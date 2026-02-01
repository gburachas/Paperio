"""Google AI Studio (Gemini) provider implementation."""
from typing import Optional, List, AsyncIterator
import google.generativeai as genai
from PIL import Image
import io

from .base import AIProvider
from config import settings


class GoogleProvider(AIProvider):
    """Google AI Studio (Gemini) provider."""

    def __init__(self, model: Optional[str] = None):
        super().__init__(model or "gemini-1.5-pro")
        genai.configure(api_key=settings.google_ai_api_key)
        self.client = genai.GenerativeModel(self.model)

    @property
    def name(self) -> str:
        return "google"

    @property
    def supports_vision(self) -> bool:
        # Gemini Pro Vision and 1.5 models support vision
        vision_models = ["gemini-1.5", "gemini-pro-vision", "gemini-2.0"]
        return any(vm in self.model for vm in vision_models)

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

        generation_config = genai.GenerationConfig(
            max_output_tokens=max_tokens,
            temperature=temperature
        )

        response = await self.client.generate_content_async(
            full_prompt,
            generation_config=generation_config
        )

        return response.text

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

        generation_config = genai.GenerationConfig(
            max_output_tokens=max_tokens,
            temperature=temperature
        )

        response = await self.client.generate_content_async(
            full_prompt,
            generation_config=generation_config,
            stream=True
        )

        async for chunk in response:
            if chunk.text:
                yield chunk.text

    async def describe_image(
        self,
        image_data: bytes,
        prompt: str = "Describe this image in detail, including any text, graphs, charts, or diagrams. If it's a scientific figure, explain what it shows.",
        mime_type: str = "image/png"
    ) -> str:
        """Describe an image using Gemini Vision."""
        if not self.supports_vision:
            raise ValueError(f"Model {self.model} does not support vision")

        # Convert bytes to PIL Image
        image = Image.open(io.BytesIO(image_data))

        response = await self.client.generate_content_async([prompt, image])

        return response.text

    async def get_available_models(self) -> List[str]:
        """Get list of available models."""
        return [
            "gemini-1.5-pro",
            "gemini-1.5-flash",
            "gemini-1.0-pro",
            "gemini-2.0-flash-exp"
        ]
