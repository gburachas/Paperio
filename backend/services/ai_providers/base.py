"""Base class for AI providers."""
from abc import ABC, abstractmethod
from typing import Optional, List, AsyncIterator
import base64


class AIProvider(ABC):
    """Abstract base class for AI providers."""

    def __init__(self, model: Optional[str] = None):
        self.model = model

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider name."""
        pass

    @property
    @abstractmethod
    def supports_vision(self) -> bool:
        """Return whether this provider supports vision/image inputs."""
        pass

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> str:
        """Generate text from a prompt."""
        pass

    @abstractmethod
    async def generate_text_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> AsyncIterator[str]:
        """Generate text with streaming response."""
        pass

    @abstractmethod
    async def describe_image(
        self,
        image_data: bytes,
        prompt: str = "Describe this image in detail.",
        mime_type: str = "image/png"
    ) -> str:
        """Describe an image using vision capabilities."""
        pass

    @abstractmethod
    async def get_available_models(self) -> List[str]:
        """Get list of available models for this provider."""
        pass

    def encode_image(self, image_data: bytes) -> str:
        """Encode image data to base64."""
        return base64.b64encode(image_data).decode("utf-8")
