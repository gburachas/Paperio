"""Paper download service for arXiv and other sources."""
import os
import re
import asyncio
from typing import Optional
import aiohttp
import aiofiles

from config import settings


async def download_arxiv_paper(
    url: str,
    output_dir: Optional[str] = None
) -> str:
    """
    Download a paper from arXiv.

    Args:
        url: arXiv URL (abs or pdf page)
        output_dir: Directory to save the PDF

    Returns:
        Path to downloaded PDF
    """
    output_dir = output_dir or settings.papers_dir
    os.makedirs(output_dir, exist_ok=True)

    # Extract arXiv ID from URL
    arxiv_id = extract_arxiv_id(url)
    if not arxiv_id:
        raise ValueError(f"Could not extract arXiv ID from URL: {url}")

    # Construct PDF URL
    pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"

    # Generate filename
    filename = f"{arxiv_id.replace('/', '_')}.pdf"
    output_path = os.path.join(output_dir, filename)

    # Download
    async with aiohttp.ClientSession() as session:
        async with session.get(pdf_url) as response:
            if response.status != 200:
                raise Exception(f"Failed to download paper: HTTP {response.status}")

            content = await response.read()

            async with aiofiles.open(output_path, 'wb') as f:
                await f.write(content)

    return output_path


def extract_arxiv_id(url: str) -> Optional[str]:
    """Extract arXiv ID from various URL formats."""
    patterns = [
        r'arxiv\.org/abs/(\d+\.\d+)',      # https://arxiv.org/abs/2301.12345
        r'arxiv\.org/pdf/(\d+\.\d+)',      # https://arxiv.org/pdf/2301.12345
        r'arxiv\.org/abs/([\w-]+/\d+)',    # Old format: arxiv.org/abs/cs/0123456
        r'arxiv\.org/pdf/([\w-]+/\d+)',    # Old format PDF
        r'arxiv:(\d+\.\d+)',               # arxiv:2301.12345
        r'^(\d+\.\d+)$',                    # Just the ID
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    return None


async def download_pdf_from_url(
    url: str,
    output_dir: Optional[str] = None,
    filename: Optional[str] = None
) -> str:
    """
    Download a PDF from any URL.

    Args:
        url: URL to PDF
        output_dir: Directory to save the PDF
        filename: Optional filename (auto-generated if not provided)

    Returns:
        Path to downloaded PDF
    """
    output_dir = output_dir or settings.papers_dir
    os.makedirs(output_dir, exist_ok=True)

    # Generate filename if not provided
    if not filename:
        # Extract from URL
        url_filename = url.split("/")[-1].split("?")[0]
        if url_filename.endswith(".pdf"):
            filename = url_filename
        else:
            import hashlib
            hash_str = hashlib.md5(url.encode()).hexdigest()[:8]
            filename = f"paper_{hash_str}.pdf"

    output_path = os.path.join(output_dir, filename)

    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status != 200:
                raise Exception(f"Failed to download PDF: HTTP {response.status}")

            content_type = response.headers.get("Content-Type", "")
            if "pdf" not in content_type.lower() and not url.endswith(".pdf"):
                raise Exception(f"URL does not appear to be a PDF: {content_type}")

            content = await response.read()

            async with aiofiles.open(output_path, 'wb') as f:
                await f.write(content)

    return output_path


class PaperDownloader:
    """High-level paper download manager."""

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = output_dir or settings.papers_dir

    async def download(self, url: str) -> str:
        """
        Download a paper from URL.
        Automatically detects source and uses appropriate method.
        """
        # Check if it's arXiv
        if "arxiv.org" in url or url.startswith("arxiv:"):
            return await download_arxiv_paper(url, self.output_dir)

        # Generic PDF download
        return await download_pdf_from_url(url, self.output_dir)

    async def download_by_arxiv_id(self, arxiv_id: str) -> str:
        """Download a paper by arXiv ID."""
        url = f"https://arxiv.org/abs/{arxiv_id}"
        return await download_arxiv_paper(url, self.output_dir)
