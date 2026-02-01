"""Image description service using multimodal LLMs."""
import os
from typing import Optional, List, Dict, Any
import aiofiles

from config import settings


class ImageDescriber:
    """
    Describe images from research papers using multimodal LLMs.
    """

    def __init__(self, provider=None):
        self.provider = provider

    async def get_provider(self):
        """Get or create AI provider."""
        if self.provider is None:
            from services.ai_providers import get_ai_provider
            self.provider = await get_ai_provider()
        return self.provider

    async def describe_image(
        self,
        image_path: str,
        context: Optional[str] = None
    ) -> str:
        """
        Describe a single image.

        Args:
            image_path: Path to the image file
            context: Optional context about the paper/figure

        Returns:
            Description of the image
        """
        provider = await self.get_provider()

        if not provider.supports_vision:
            return "[Image description not available - selected model does not support vision]"

        # Read image file
        async with aiofiles.open(image_path, 'rb') as f:
            image_data = await f.read()

        # Determine MIME type
        ext = os.path.splitext(image_path)[1].lower()
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp',
            '.bmp': 'image/bmp'
        }
        mime_type = mime_types.get(ext, 'image/png')

        # Build prompt
        prompt = """Describe this figure from a research paper in detail. Include:
1. The type of figure (graph, chart, diagram, photograph, etc.)
2. What data or information is being presented
3. Key observations and trends visible in the figure
4. Any text, labels, or legends shown
5. The significance of this figure in a research context

Be thorough but concise. Focus on extracting all meaningful information."""

        if context:
            prompt += f"\n\nContext about this paper:\n{context}"

        description = await provider.describe_image(image_data, prompt, mime_type)

        return description

    async def describe_all_images(
        self,
        images: List[Dict[str, Any]],
        paper_context: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Describe all images from a paper.

        Args:
            images: List of image info dicts with 'path' key
            paper_context: Optional context about the paper

        Returns:
            Updated image list with descriptions
        """
        provider = await self.get_provider()

        if not provider.supports_vision:
            # Return images without descriptions
            for img in images:
                img["description"] = "[Vision model not available]"
            return images

        for img in images:
            try:
                if os.path.exists(img["path"]):
                    description = await self.describe_image(
                        img["path"],
                        context=paper_context
                    )
                    img["description"] = description
                else:
                    img["description"] = "[Image file not found]"
            except Exception as e:
                img["description"] = f"[Error describing image: {str(e)}]"

        return images

    async def describe_figure_with_caption(
        self,
        image_path: str,
        caption: str
    ) -> str:
        """
        Describe a figure using both the image and its caption.

        Args:
            image_path: Path to the image file
            caption: Figure caption from the paper

        Returns:
            Enhanced description incorporating caption
        """
        provider = await self.get_provider()

        if not provider.supports_vision:
            return f"[Figure caption: {caption}]"

        async with aiofiles.open(image_path, 'rb') as f:
            image_data = await f.read()

        ext = os.path.splitext(image_path)[1].lower()
        mime_type = f'image/{ext.lstrip(".")}'
        if ext in ['.jpg']:
            mime_type = 'image/jpeg'

        prompt = f"""This is a figure from a research paper with the caption: "{caption}"

Please provide a detailed description of what this figure shows, interpreting it in the context of the caption. Include:
1. What type of visualization this is
2. What the main data or concept being shown is
3. Key findings or patterns visible
4. How this relates to the caption
5. Any additional details or text visible in the figure

Be specific and technical where appropriate."""

        description = await provider.describe_image(image_data, prompt, mime_type)

        return description
