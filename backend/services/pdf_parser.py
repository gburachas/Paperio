"""Visual PDF parsing with image extraction using PyMuPDF."""
import os
import re
import json
from typing import Dict, List, Any, Optional
import fitz  # PyMuPDF

from config import settings


class PDFParser:
    """
    Visual PDF parser that extracts text, images, and structure.
    Maintains the relationship between text and figures.
    """

    def __init__(self, images_dir: Optional[str] = None):
        self.images_dir = images_dir or settings.images_dir

    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Parse a PDF file and extract text, images, and metadata.

        Returns:
            dict with keys: title, authors, abstract, text, images, metadata
        """
        doc = fitz.open(file_path)

        result = {
            "title": None,
            "authors": [],
            "abstract": None,
            "text": "",
            "images": [],
            "metadata": {},
            "pages": []
        }

        # Extract metadata
        metadata = doc.metadata
        if metadata:
            result["metadata"] = {
                "title": metadata.get("title", ""),
                "author": metadata.get("author", ""),
                "subject": metadata.get("subject", ""),
                "keywords": metadata.get("keywords", ""),
                "creator": metadata.get("creator", ""),
                "producer": metadata.get("producer", ""),
                "page_count": len(doc)
            }
            if metadata.get("title"):
                result["title"] = metadata["title"]

        full_text = []
        all_images = []

        for page_num, page in enumerate(doc):
            page_data = {
                "number": page_num + 1,
                "text": "",
                "images": []
            }

            # Extract text with blocks for structure
            blocks = page.get_text("dict")["blocks"]
            page_text_parts = []

            for block in blocks:
                if block["type"] == 0:  # Text block
                    for line in block.get("lines", []):
                        line_text = ""
                        for span in line.get("spans", []):
                            line_text += span.get("text", "")
                        page_text_parts.append(line_text)

            page_text = "\n".join(page_text_parts)
            page_data["text"] = page_text
            full_text.append(page_text)

            # Extract images
            image_list = page.get_images()
            for img_idx, img in enumerate(image_list):
                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    image_ext = base_image["ext"]
                    mime_type = f"image/{image_ext}"

                    # Generate unique filename
                    base_name = os.path.splitext(os.path.basename(file_path))[0]
                    image_filename = f"{base_name}_page{page_num + 1}_img{img_idx + 1}.{image_ext}"
                    image_path = os.path.join(self.images_dir, image_filename)

                    # Save image
                    os.makedirs(self.images_dir, exist_ok=True)
                    with open(image_path, "wb") as f:
                        f.write(image_bytes)

                    # Get image dimensions
                    pix = fitz.Pixmap(doc, xref)
                    width, height = pix.width, pix.height

                    image_info = {
                        "page": page_num + 1,
                        "index": img_idx + 1,
                        "path": image_path,
                        "filename": image_filename,
                        "mime_type": mime_type,
                        "width": width,
                        "height": height,
                        "xref": xref,
                        "description": None  # Will be filled by image describer
                    }

                    page_data["images"].append(image_info)
                    all_images.append(image_info)

                except Exception as e:
                    print(f"Error extracting image {img_idx} from page {page_num + 1}: {e}")

            result["pages"].append(page_data)

        doc.close()

        # Combine all text
        result["text"] = "\n\n".join(full_text)
        result["images"] = all_images

        # Extract title from first page if not in metadata
        if not result["title"] and full_text:
            result["title"] = self._extract_title(full_text[0])

        # Extract abstract
        result["abstract"] = self._extract_abstract(result["text"])

        # Extract authors
        result["authors"] = self._extract_authors(result["text"][:3000])

        return result

    def _extract_title(self, first_page_text: str) -> Optional[str]:
        """Extract title from first page text."""
        lines = first_page_text.strip().split("\n")

        # Title is usually in the first few lines, largest font
        # Simple heuristic: first non-empty line that's reasonably long
        for line in lines[:10]:
            line = line.strip()
            if len(line) > 10 and len(line) < 300:
                # Skip common non-title lines
                skip_patterns = [
                    r'^abstract', r'^introduction', r'^keywords',
                    r'^\d+\.', r'^arxiv:', r'^preprint'
                ]
                if not any(re.match(p, line.lower()) for p in skip_patterns):
                    return line

        return None

    def _extract_abstract(self, text: str) -> Optional[str]:
        """Extract abstract from paper text."""
        # Look for abstract section
        patterns = [
            r'abstract[:\s]*\n?(.*?)(?=\n\s*(?:1\.?\s*)?introduction|\n\s*keywords|\n\s*\d+\.\s)',
            r'abstract[:\s]*\n?(.*?)(?=\n{2,})',
        ]

        text_lower = text.lower()

        for pattern in patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE | re.DOTALL)
            if match:
                abstract = match.group(1).strip()
                # Get original case from text
                start = text_lower.find(abstract)
                if start >= 0:
                    abstract = text[start:start + len(abstract)]
                if len(abstract) > 50:  # Reasonable abstract length
                    return abstract[:2000]  # Limit length

        return None

    def _extract_authors(self, text: str) -> List[str]:
        """Extract authors from paper text."""
        # This is a simplified extraction
        # In practice, author extraction is complex and may need LLM assistance

        # Look for common author patterns
        lines = text.split("\n")
        authors = []

        for i, line in enumerate(lines[:20]):
            line = line.strip()
            # Skip empty lines and title-like lines
            if not line or len(line) > 200:
                continue

            # Check for email patterns (authors often have emails)
            if "@" in line:
                # Extract name before email
                parts = re.split(r'\s*[<(]?\S+@\S+[>)]?\s*', line)
                for part in parts:
                    if part.strip() and len(part.strip()) > 2:
                        authors.append(part.strip())

            # Check for comma-separated names pattern
            if "," in line and len(line) < 200:
                # Could be author list
                names = [n.strip() for n in line.split(",")]
                if all(len(n) < 50 and len(n.split()) <= 4 for n in names if n):
                    authors.extend(names)

        # Remove duplicates while preserving order
        seen = set()
        unique_authors = []
        for author in authors:
            if author and author not in seen:
                seen.add(author)
                unique_authors.append(author)

        return unique_authors[:20]  # Limit to reasonable number


class PDFParserResult:
    """Typed result from PDF parsing."""

    def __init__(self, data: Dict[str, Any]):
        self.title = data.get("title")
        self.authors = data.get("authors", [])
        self.abstract = data.get("abstract")
        self.text = data.get("text", "")
        self.images = data.get("images", [])
        self.metadata = data.get("metadata", {})
        self.pages = data.get("pages", [])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "authors": self.authors,
            "abstract": self.abstract,
            "text": self.text,
            "images": self.images,
            "metadata": self.metadata,
            "pages": self.pages
        }
