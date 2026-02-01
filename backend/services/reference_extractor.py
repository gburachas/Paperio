"""Reference extraction from paper text."""
import re
from typing import List, Dict, Any, Optional


class ReferenceExtractor:
    """
    Extract and parse references/citations from paper text.
    Supports multiple citation formats.
    """

    def __init__(self):
        # Common patterns for reference sections
        self.section_patterns = [
            r'\n\s*references\s*\n',
            r'\n\s*bibliography\s*\n',
            r'\n\s*works cited\s*\n',
            r'\n\s*literature cited\s*\n',
        ]

        # Patterns for numbered references
        self.numbered_patterns = [
            r'\[(\d+)\]\s*([^\[]+)',  # [1] Author...
            r'^(\d+)\.\s+([^\n]+)',   # 1. Author...
            r'^\((\d+)\)\s*([^\n]+)', # (1) Author...
        ]

    async def extract(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract references from paper text.

        Returns:
            List of dicts with: number, raw, title, authors, year, venue
        """
        references = []

        # Find references section
        ref_section = self._find_references_section(text)
        if not ref_section:
            return references

        # Extract individual references
        raw_refs = self._split_references(ref_section)

        for idx, raw_ref in enumerate(raw_refs):
            parsed = self._parse_reference(raw_ref, idx + 1)
            if parsed:
                references.append(parsed)

        return references

    def _find_references_section(self, text: str) -> Optional[str]:
        """Find and extract the references section from text."""
        text_lower = text.lower()

        for pattern in self.section_patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                start = match.end()
                # Find end of references (next major section or end of document)
                end_patterns = [
                    r'\n\s*appendix',
                    r'\n\s*supplementary',
                    r'\n\s*acknowledgment',
                    r'\n\s*author contributions',
                ]

                end_pos = len(text)
                for end_pattern in end_patterns:
                    end_match = re.search(end_pattern, text_lower[start:], re.IGNORECASE)
                    if end_match:
                        end_pos = min(end_pos, start + end_match.start())

                return text[start:end_pos]

        return None

    def _split_references(self, ref_section: str) -> List[str]:
        """Split references section into individual references."""
        references = []

        # Try numbered format first
        for pattern in self.numbered_patterns:
            matches = list(re.finditer(pattern, ref_section, re.MULTILINE))
            if len(matches) >= 3:  # At least 3 references to be valid
                for match in matches:
                    ref_text = match.group(2).strip() if len(match.groups()) > 1 else match.group(0)
                    if ref_text:
                        references.append(ref_text)
                return references

        # Fall back to line-based splitting
        lines = ref_section.strip().split("\n")
        current_ref = []

        for line in lines:
            line = line.strip()
            if not line:
                if current_ref:
                    references.append(" ".join(current_ref))
                    current_ref = []
            else:
                # Check if this starts a new reference
                if re.match(r'^[\[\(]?\d+[\]\)]?\.?\s', line) and current_ref:
                    references.append(" ".join(current_ref))
                    current_ref = [line]
                else:
                    current_ref.append(line)

        if current_ref:
            references.append(" ".join(current_ref))

        return references

    def _parse_reference(self, raw_ref: str, number: int) -> Optional[Dict[str, Any]]:
        """Parse a single reference string."""
        if len(raw_ref) < 10:
            return None

        result = {
            "number": number,
            "raw": raw_ref,
            "title": None,
            "authors": [],
            "year": None,
            "venue": None
        }

        # Extract year
        year_match = re.search(r'\b(19|20)\d{2}\b', raw_ref)
        if year_match:
            result["year"] = int(year_match.group())

        # Try to extract title (usually in quotes or after year)
        title_patterns = [
            r'"([^"]+)"',  # Quoted title
            r"'([^']+)'",  # Single-quoted title
            r'\.\s*([^.]+)\.\s*(?:In|Proceedings|Journal|Conference|arXiv)',  # Title before venue
        ]

        for pattern in title_patterns:
            match = re.search(pattern, raw_ref)
            if match:
                title = match.group(1).strip()
                if len(title) > 10:
                    result["title"] = title
                    break

        # If no title found, try heuristic extraction
        if not result["title"]:
            result["title"] = self._extract_title_heuristic(raw_ref)

        # Extract authors (usually before year or title)
        result["authors"] = self._extract_authors(raw_ref)

        # Extract venue
        venue_patterns = [
            r'(?:In\s+)?(?:Proceedings\s+of\s+)?(?:the\s+)?(\d+(?:st|nd|rd|th)?\s+[^,\.]+(?:Conference|Workshop|Symposium)[^,\.]*)',
            r'(?:In\s+)?([A-Z][^,]+(?:Journal|Review|Transactions)[^,\.]*)',
            r'arXiv(?:\s+preprint)?\s*(arXiv:\d+\.\d+)',
            r'(NeurIPS|ICML|ICLR|CVPR|ICCV|ECCV|ACL|EMNLP|NAACL)',
        ]

        for pattern in venue_patterns:
            match = re.search(pattern, raw_ref, re.IGNORECASE)
            if match:
                result["venue"] = match.group(1).strip()
                break

        return result

    def _extract_title_heuristic(self, raw_ref: str) -> Optional[str]:
        """Extract title using heuristics when patterns fail."""
        # Remove author names (usually at start)
        # Titles often start after author names and before venue/year

        # Split by periods
        parts = raw_ref.split(".")

        for i, part in enumerate(parts):
            part = part.strip()
            # Skip short parts and parts that look like initials
            if len(part) < 15:
                continue
            # Skip parts with venue keywords
            if any(kw in part.lower() for kw in ['proceedings', 'conference', 'journal', 'arxiv']):
                continue
            # Skip author-like parts (has "and" or multiple commas)
            if part.count(',') > 2 or ' and ' in part.lower():
                continue

            # This might be the title
            return part

        return None

    def _extract_authors(self, raw_ref: str) -> List[str]:
        """Extract author names from reference."""
        authors = []

        # Authors are usually at the beginning
        # Look for patterns like "Name, Name, and Name"

        # Get text before year or title
        parts = re.split(r'\b(19|20)\d{2}\b', raw_ref)
        if parts:
            author_section = parts[0]

            # Split by "and" or commas
            names = re.split(r',\s*(?:and\s+)?|\s+and\s+', author_section)

            for name in names:
                name = name.strip()
                # Filter out non-name parts
                if len(name) > 2 and len(name) < 50:
                    # Check if it looks like a name
                    if re.match(r'^[A-Z][a-z]+', name) or re.match(r'^[A-Z]\.', name):
                        authors.append(name)

        return authors[:10]  # Limit to 10 authors
