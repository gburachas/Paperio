"""Recursive paper ingestion service."""
import asyncio
from typing import Optional, Set
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import settings
from db import Paper, Reference
from .arxiv_search import ArxivSearcher
from .paper_downloader import PaperDownloader
from .pdf_parser import PDFParser
from .reference_extractor import ReferenceExtractor
from api.websocket import get_manager


class RecursiveIngestionService:
    """
    Service for recursively ingesting papers and their references.
    Uses LLM to rank importance and downloads top references.
    """

    def __init__(
        self,
        max_depth: int = 3,
        importance_threshold: float = 7.0,
        max_refs_per_paper: int = 5
    ):
        self.max_depth = max_depth
        self.importance_threshold = importance_threshold
        self.max_refs_per_paper = max_refs_per_paper
        self.visited_papers: Set[str] = set()

        # Initialize services
        self.arxiv_searcher = ArxivSearcher()
        self.downloader = PaperDownloader()
        self.pdf_parser = PDFParser()
        self.ref_extractor = ReferenceExtractor()

        # Database connection
        self.engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        self.Session = sessionmaker(bind=self.engine)

        # WebSocket manager for progress updates
        self.ws_manager = get_manager()

    async def ingest(self, paper_id: int) -> None:
        """
        Start recursive ingestion from a paper.

        Args:
            paper_id: ID of the root paper to start from
        """
        with self.Session() as session:
            paper = session.query(Paper).filter(Paper.id == paper_id).first()
            if not paper:
                return

            # Mark as visited
            if paper.arxiv_id:
                self.visited_papers.add(paper.arxiv_id)

            await self._send_progress(
                paper_id,
                "starting",
                f"Starting recursive ingestion from '{paper.title}'"
            )

            # Process this paper's references
            await self._process_paper_references(paper_id, paper.depth)

            await self._send_progress(
                paper_id,
                "complete",
                "Recursive ingestion complete"
            )

    async def _process_paper_references(
        self,
        paper_id: int,
        current_depth: int
    ) -> None:
        """Process references for a paper and recursively ingest important ones."""
        if current_depth >= self.max_depth:
            await self._send_progress(
                paper_id,
                "depth_limit",
                f"Reached maximum depth ({self.max_depth})"
            )
            return

        with self.Session() as session:
            paper = session.query(Paper).filter(Paper.id == paper_id).first()
            if not paper:
                return

            references = session.query(Reference).filter(
                Reference.paper_id == paper_id,
                Reference.importance_score >= self.importance_threshold,
                Reference.ingested == False,
                Reference.arxiv_url != None
            ).order_by(Reference.importance_score.desc()).limit(
                self.max_refs_per_paper
            ).all()

            if not references:
                await self._send_progress(
                    paper_id,
                    "no_refs",
                    "No important references to ingest"
                )
                return

            await self._send_progress(
                paper_id,
                "processing_refs",
                f"Processing {len(references)} important references",
                details={"count": len(references)}
            )

            for idx, ref in enumerate(references):
                try:
                    await self._ingest_reference(
                        ref.id,
                        paper_id,
                        current_depth + 1,
                        idx + 1,
                        len(references)
                    )
                except Exception as e:
                    await self._send_progress(
                        paper_id,
                        "error",
                        f"Error ingesting reference: {str(e)}"
                    )

    async def _ingest_reference(
        self,
        ref_id: int,
        parent_id: int,
        depth: int,
        current: int,
        total: int
    ) -> Optional[int]:
        """Ingest a single reference."""
        with self.Session() as session:
            ref = session.query(Reference).filter(Reference.id == ref_id).first()
            if not ref or not ref.arxiv_url:
                return None

            # Check if already visited
            if ref.arxiv_id and ref.arxiv_id in self.visited_papers:
                await self._send_progress(
                    parent_id,
                    "skipped",
                    f"Skipping already visited paper: {ref.parsed_title}",
                    details={"ref_id": ref_id}
                )
                return None

            await self._send_progress(
                parent_id,
                "downloading",
                f"Downloading reference {current}/{total}: {ref.parsed_title}",
                progress=current / total,
                details={"ref_id": ref_id, "title": ref.parsed_title}
            )

            try:
                # Download paper
                file_path = await self.downloader.download(ref.arxiv_url)

                # Create paper record
                new_paper = Paper(
                    title=ref.parsed_title,
                    arxiv_id=ref.arxiv_id,
                    url=ref.arxiv_url,
                    file_path=file_path,
                    parent_id=parent_id,
                    depth=depth,
                    importance_score=ref.importance_score,
                    status="downloading"
                )
                session.add(new_paper)
                session.commit()
                session.refresh(new_paper)

                paper_id = new_paper.id

                # Mark as visited
                if ref.arxiv_id:
                    self.visited_papers.add(ref.arxiv_id)

                # Update reference
                ref.ingested = True
                ref.child_paper_id = paper_id
                session.commit()

            except Exception as e:
                await self._send_progress(
                    parent_id,
                    "download_error",
                    f"Failed to download: {str(e)}"
                )
                return None

        # Parse the downloaded paper
        await self._parse_paper(paper_id, parent_id)

        # Extract and rank references
        await self._extract_and_rank_refs(paper_id, parent_id)

        # Recursively process this paper's references
        await self._process_paper_references(paper_id, depth)

        return paper_id

    async def _parse_paper(self, paper_id: int, parent_id: int) -> None:
        """Parse a downloaded paper."""
        with self.Session() as session:
            paper = session.query(Paper).filter(Paper.id == paper_id).first()
            if not paper or not paper.file_path:
                return

            await self._send_progress(
                parent_id,
                "parsing",
                f"Parsing: {paper.title}",
                details={"paper_id": paper_id}
            )

            try:
                paper.status = "parsing"
                session.commit()

                result = self.pdf_parser.parse(paper.file_path)

                paper.title = result.get("title") or paper.title
                paper.authors = str(result.get("authors", []))
                paper.abstract = result.get("abstract")
                paper.parsed_content = result.get("text")
                paper.images_json = str(result.get("images", []))
                paper.status = "parsed"
                session.commit()

            except Exception as e:
                paper.status = "error"
                paper.error_message = str(e)
                session.commit()
                raise

    async def _extract_and_rank_refs(
        self,
        paper_id: int,
        parent_id: int
    ) -> None:
        """Extract references and rank their importance."""
        with self.Session() as session:
            paper = session.query(Paper).filter(Paper.id == paper_id).first()
            if not paper or not paper.parsed_content:
                return

            await self._send_progress(
                parent_id,
                "extracting_refs",
                f"Extracting references from: {paper.title}",
                details={"paper_id": paper_id}
            )

            try:
                paper.status = "extracting_refs"
                session.commit()

                # Extract references
                refs = await self.ref_extractor.extract(paper.parsed_content)

                for ref_data in refs:
                    ref = Reference(
                        paper_id=paper_id,
                        raw_citation=ref_data.get("raw", ""),
                        citation_number=ref_data.get("number"),
                        parsed_title=ref_data.get("title"),
                        parsed_authors=str(ref_data.get("authors", [])),
                        parsed_year=ref_data.get("year"),
                        parsed_venue=ref_data.get("venue")
                    )
                    session.add(ref)

                session.commit()

                # Find arXiv URLs
                await self._find_arxiv_urls(paper_id)

                # Rank importance
                await self._rank_importance(paper_id, parent_id)

                paper.status = "ready"
                session.commit()

            except Exception as e:
                paper.status = "error"
                paper.error_message = str(e)
                session.commit()

    async def _find_arxiv_urls(self, paper_id: int) -> None:
        """Find arXiv URLs for references."""
        with self.Session() as session:
            refs = session.query(Reference).filter(
                Reference.paper_id == paper_id,
                Reference.arxiv_url == None
            ).all()

            for ref in refs:
                if ref.parsed_title:
                    try:
                        result = await self.arxiv_searcher.search(
                            title=ref.parsed_title,
                            authors=ref.parsed_authors,
                            year=ref.parsed_year
                        )
                        if result:
                            ref.arxiv_url = result.get("url")
                            ref.arxiv_id = result.get("arxiv_id")
                            ref.confidence_score = result.get("confidence", 0)
                    except Exception:
                        pass

            session.commit()

    async def _rank_importance(self, paper_id: int, parent_id: int) -> None:
        """Rank reference importance using LLM."""
        from services.ai_providers import get_ai_provider

        with self.Session() as session:
            paper = session.query(Paper).filter(Paper.id == paper_id).first()
            refs = session.query(Reference).filter(
                Reference.paper_id == paper_id
            ).all()

            if not paper or not refs:
                return

            await self._send_progress(
                parent_id,
                "ranking",
                f"Ranking reference importance for: {paper.title}",
                details={"paper_id": paper_id, "ref_count": len(refs)}
            )

            try:
                provider = await get_ai_provider()

                ref_list = "\n".join([
                    f"{r.citation_number}. {r.parsed_title or r.raw_citation[:150]}"
                    for r in refs[:30]  # Limit to 30 references
                ])

                prompt = f"""Rate each reference's importance for understanding this paper (0-10 scale).

Paper: {paper.title}
Abstract: {paper.abstract or paper.parsed_content[:1000]}

References:
{ref_list}

For each reference, output: NUMBER|SCORE|REASON
One per line. Higher scores for foundational/methodology papers."""

                response = await provider.generate_text(prompt)

                # Parse response
                for line in response.strip().split("\n"):
                    parts = line.split("|")
                    if len(parts) >= 2:
                        try:
                            num = int(parts[0].strip().rstrip('.'))
                            score = float(parts[1].strip())
                            reason = parts[2].strip() if len(parts) > 2 else ""

                            for ref in refs:
                                if ref.citation_number == num:
                                    ref.importance_score = score
                                    ref.importance_reason = reason
                                    break
                        except ValueError:
                            continue

                session.commit()

            except Exception as e:
                print(f"Error ranking references: {e}")

    async def _send_progress(
        self,
        paper_id: int,
        status: str,
        message: str,
        progress: float = 0,
        details: dict = None
    ) -> None:
        """Send progress update via WebSocket."""
        await self.ws_manager.send_progress(
            paper_id=paper_id,
            status=status,
            message=message,
            progress=progress,
            details=details or {}
        )
