"""ArXiv API integration with fuzzy matching."""
import re
import asyncio
from typing import Optional, Dict, Any, List
import arxiv
from rapidfuzz import fuzz, process


class ArxivSearcher:
    """
    Search arXiv for papers with fuzzy title matching.
    Handles variations between arXiv and published versions.
    """

    def __init__(self, min_confidence: float = 0.7):
        self.min_confidence = min_confidence
        self.client = arxiv.Client()

    async def search(
        self,
        title: Optional[str] = None,
        authors: Optional[str] = None,
        year: Optional[int] = None,
        max_results: int = 5
    ) -> Optional[Dict[str, Any]]:
        """
        Search arXiv for a paper.

        Args:
            title: Paper title to search for
            authors: Author names (comma-separated or list string)
            year: Publication year
            max_results: Maximum number of results to consider

        Returns:
            Dict with arxiv_id, url, title, confidence, or None if not found
        """
        if not title:
            return None

        # Clean and prepare search query
        search_title = self._clean_title(title)

        # Build query
        query_parts = [f'ti:"{search_title}"']

        # Add author if available
        if authors:
            author_list = self._parse_authors(authors)
            if author_list:
                # Use first author's last name
                first_author = author_list[0].split()[-1]
                query_parts.append(f'au:{first_author}')

        query = " AND ".join(query_parts)

        # Search arXiv (run in executor since arxiv library is sync)
        try:
            results = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: list(self.client.results(
                    arxiv.Search(
                        query=query,
                        max_results=max_results,
                        sort_by=arxiv.SortCriterion.Relevance
                    )
                ))
            )
        except Exception as e:
            print(f"ArXiv search error: {e}")
            # Try simpler search
            try:
                results = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: list(self.client.results(
                        arxiv.Search(
                            query=search_title,
                            max_results=max_results,
                            sort_by=arxiv.SortCriterion.Relevance
                        )
                    ))
                )
            except Exception:
                return None

        if not results:
            return None

        # Find best match using fuzzy matching
        best_match = self._find_best_match(title, results, year)

        return best_match

    def _clean_title(self, title: str) -> str:
        """Clean title for search."""
        # Remove common artifacts
        title = re.sub(r'\s+', ' ', title)
        title = title.strip()

        # Remove quotes
        title = title.replace('"', '').replace("'", '')

        # Remove trailing punctuation
        title = title.rstrip('.,;:')

        return title

    def _parse_authors(self, authors: str) -> List[str]:
        """Parse author string into list."""
        if not authors:
            return []

        # Handle JSON-like format
        if authors.startswith('['):
            try:
                import json
                return json.loads(authors.replace("'", '"'))
            except Exception:
                pass

        # Split by common delimiters
        author_list = re.split(r',\s*(?:and\s+)?|\s+and\s+', authors)
        return [a.strip() for a in author_list if a.strip()]

    def _find_best_match(
        self,
        query_title: str,
        results: List[Any],
        year: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """Find the best matching result using fuzzy matching."""
        query_title_clean = self._clean_title(query_title).lower()

        candidates = []

        for result in results:
            result_title = result.title
            result_title_clean = self._clean_title(result_title).lower()

            # Calculate fuzzy match score
            ratio = fuzz.ratio(query_title_clean, result_title_clean) / 100
            partial_ratio = fuzz.partial_ratio(query_title_clean, result_title_clean) / 100
            token_sort_ratio = fuzz.token_sort_ratio(query_title_clean, result_title_clean) / 100

            # Weighted average
            confidence = (ratio * 0.3 + partial_ratio * 0.3 + token_sort_ratio * 0.4)

            # Year bonus
            if year:
                result_year = result.published.year
                if result_year == year:
                    confidence = min(1.0, confidence + 0.1)
                elif abs(result_year - year) <= 1:
                    confidence = min(1.0, confidence + 0.05)

            candidates.append({
                "arxiv_id": result.entry_id.split("/")[-1],
                "url": result.entry_id,
                "pdf_url": result.pdf_url,
                "title": result.title,
                "authors": [a.name for a in result.authors],
                "abstract": result.summary,
                "published": result.published.isoformat(),
                "confidence": confidence
            })

        if not candidates:
            return None

        # Sort by confidence
        candidates.sort(key=lambda x: x["confidence"], reverse=True)

        best = candidates[0]

        # Only return if confidence is above threshold
        if best["confidence"] >= self.min_confidence:
            return best

        return None

    async def search_batch(
        self,
        references: List[Dict[str, Any]],
        max_concurrent: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Search for multiple references concurrently.

        Args:
            references: List of reference dicts with title, authors, year
            max_concurrent: Maximum concurrent searches

        Returns:
            List of results (same order as input)
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def search_one(ref: Dict[str, Any]) -> Dict[str, Any]:
            async with semaphore:
                result = await self.search(
                    title=ref.get("parsed_title") or ref.get("title"),
                    authors=ref.get("parsed_authors") or ref.get("authors"),
                    year=ref.get("parsed_year") or ref.get("year")
                )
                return {
                    "reference": ref,
                    "arxiv_result": result
                }

        tasks = [search_one(ref) for ref in references]
        results = await asyncio.gather(*tasks)

        return results

    async def get_paper_info(self, arxiv_id: str) -> Optional[Dict[str, Any]]:
        """Get paper information by arXiv ID."""
        try:
            results = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: list(self.client.results(
                    arxiv.Search(id_list=[arxiv_id])
                ))
            )

            if results:
                result = results[0]
                return {
                    "arxiv_id": arxiv_id,
                    "url": result.entry_id,
                    "pdf_url": result.pdf_url,
                    "title": result.title,
                    "authors": [a.name for a in result.authors],
                    "abstract": result.summary,
                    "published": result.published.isoformat()
                }
        except Exception as e:
            print(f"Error getting arXiv paper {arxiv_id}: {e}")

        return None
