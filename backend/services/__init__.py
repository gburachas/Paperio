"""Services module for Paperio."""
from .ai_providers import get_ai_provider, AIProvider
from .pdf_parser import PDFParser
from .reference_extractor import ReferenceExtractor
from .arxiv_search import ArxivSearcher
from .paper_downloader import download_arxiv_paper
from .recursive_ingestion import RecursiveIngestionService
from .image_describer import ImageDescriber
from .vectorstore import VectorStoreClient

__all__ = [
    "get_ai_provider",
    "AIProvider",
    "PDFParser",
    "ReferenceExtractor",
    "ArxivSearcher",
    "download_arxiv_paper",
    "RecursiveIngestionService",
    "ImageDescriber",
    "VectorStoreClient",
]
