"""Reference extraction and management endpoints."""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from db import get_db, Paper, Reference
from config import settings
from services.reference_extractor import ReferenceExtractor
from services.arxiv_search import ArxivSearcher
from services.recursive_ingestion import RecursiveIngestionService


router = APIRouter()


class ReferenceResponse(BaseModel):
    """Reference response model."""
    id: int
    raw_citation: str
    citation_number: Optional[int]
    parsed_title: Optional[str]
    parsed_authors: Optional[str]
    parsed_year: Optional[int]
    parsed_venue: Optional[str]
    arxiv_url: Optional[str]
    arxiv_id: Optional[str]
    confidence_score: Optional[float]
    importance_score: Optional[float]
    importance_reason: Optional[str]
    ingested: bool
    child_paper_id: Optional[int]


class IngestRequest(BaseModel):
    """Request for recursive ingestion."""
    max_depth: Optional[int] = None
    importance_threshold: Optional[float] = None
    max_refs: Optional[int] = None


@router.post("/{paper_id}/extract-references")
async def extract_references(
    paper_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Extract references from a paper."""
    result = await db.execute(select(Paper).filter(Paper.id == paper_id))
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    if not paper.parsed_content:
        raise HTTPException(status_code=400, detail="Paper has not been parsed yet")

    # Extract references in background
    async def extract():
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        with Session() as session:
            paper_record = session.query(Paper).filter(Paper.id == paper_id).first()
            if not paper_record:
                return

            paper_record.status = "extracting_refs"
            session.commit()

            try:
                extractor = ReferenceExtractor()
                refs = await extractor.extract(paper_record.parsed_content)

                # Save references
                for idx, ref in enumerate(refs):
                    reference = Reference(
                        paper_id=paper_id,
                        raw_citation=ref.get("raw", ""),
                        citation_number=ref.get("number", idx + 1),
                        parsed_title=ref.get("title"),
                        parsed_authors=str(ref.get("authors", [])),
                        parsed_year=ref.get("year"),
                        parsed_venue=ref.get("venue")
                    )
                    session.add(reference)

                paper_record.status = "ready"
                session.commit()

            except Exception as e:
                paper_record.status = "error"
                paper_record.error_message = str(e)
                session.commit()

    background_tasks.add_task(extract)

    return {"message": "Reference extraction started", "paper_id": paper_id}


@router.get("/{paper_id}/references")
async def get_references(
    paper_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get all references for a paper."""
    result = await db.execute(
        select(Reference)
        .filter(Reference.paper_id == paper_id)
        .order_by(Reference.citation_number)
    )
    references = result.scalars().all()

    return [
        {
            "id": r.id,
            "raw_citation": r.raw_citation,
            "citation_number": r.citation_number,
            "parsed_title": r.parsed_title,
            "parsed_authors": r.parsed_authors,
            "parsed_year": r.parsed_year,
            "parsed_venue": r.parsed_venue,
            "arxiv_url": r.arxiv_url,
            "arxiv_id": r.arxiv_id,
            "confidence_score": r.confidence_score,
            "importance_score": r.importance_score,
            "importance_reason": r.importance_reason,
            "ingested": r.ingested,
            "child_paper_id": r.child_paper_id
        }
        for r in references
    ]


@router.post("/{paper_id}/references/find-arxiv")
async def find_arxiv_urls(
    paper_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Find arXiv URLs for all references using fuzzy matching."""
    result = await db.execute(
        select(Reference)
        .filter(Reference.paper_id == paper_id)
        .filter(Reference.arxiv_url == None)
    )
    references = result.scalars().all()

    if not references:
        return {"message": "No references without arXiv URLs found"}

    async def search_arxiv():
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        searcher = ArxivSearcher()

        with Session() as session:
            refs = session.query(Reference).filter(
                Reference.paper_id == paper_id,
                Reference.arxiv_url == None
            ).all()

            for ref in refs:
                try:
                    if ref.parsed_title:
                        result = await searcher.search(
                            title=ref.parsed_title,
                            authors=ref.parsed_authors,
                            year=ref.parsed_year
                        )
                        if result:
                            ref.arxiv_url = result.get("url")
                            ref.arxiv_id = result.get("arxiv_id")
                            ref.confidence_score = result.get("confidence", 0)
                            session.commit()
                except Exception as e:
                    print(f"Error searching arXiv for ref {ref.id}: {e}")

    background_tasks.add_task(search_arxiv)

    return {
        "message": f"ArXiv search started for {len(references)} references",
        "paper_id": paper_id
    }


@router.post("/{paper_id}/references/rank-importance")
async def rank_reference_importance(
    paper_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Use LLM to rank the importance of references."""
    result = await db.execute(select(Paper).filter(Paper.id == paper_id))
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    async def rank():
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from services.ai_providers import get_ai_provider

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        with Session() as session:
            paper_record = session.query(Paper).filter(Paper.id == paper_id).first()
            refs = session.query(Reference).filter(Reference.paper_id == paper_id).all()

            if not refs:
                return

            provider = await get_ai_provider()

            # Build prompt for ranking
            ref_list = "\n".join([
                f"{r.citation_number}. {r.parsed_title or r.raw_citation[:200]}"
                for r in refs
            ])

            prompt = f"""Given this research paper abstract and its references, rate each reference's importance to understanding the main paper on a scale of 0-10.

Paper Abstract:
{paper_record.abstract or paper_record.parsed_content[:2000]}

References:
{ref_list}

For each reference, provide:
1. The reference number
2. An importance score (0-10, where 10 is most important)
3. A brief reason (one sentence)

Format as: NUMBER|SCORE|REASON
One reference per line."""

            try:
                response = await provider.generate_text(prompt)

                # Parse response
                for line in response.strip().split("\n"):
                    parts = line.split("|")
                    if len(parts) >= 3:
                        try:
                            num = int(parts[0].strip())
                            score = float(parts[1].strip())
                            reason = parts[2].strip()

                            # Find matching reference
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

    background_tasks.add_task(rank)

    return {"message": "Reference importance ranking started", "paper_id": paper_id}


@router.post("/{paper_id}/references/ingest")
async def start_recursive_ingestion(
    paper_id: int,
    request: IngestRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Start recursive ingestion of important references."""
    result = await db.execute(select(Paper).filter(Paper.id == paper_id))
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    max_depth = request.max_depth or settings.max_depth
    threshold = request.importance_threshold or settings.importance_threshold
    max_refs = request.max_refs or settings.max_refs_per_paper

    async def ingest():
        service = RecursiveIngestionService(
            max_depth=max_depth,
            importance_threshold=threshold,
            max_refs_per_paper=max_refs
        )
        await service.ingest(paper_id)

    background_tasks.add_task(ingest)

    return {
        "message": "Recursive ingestion started",
        "paper_id": paper_id,
        "max_depth": max_depth,
        "importance_threshold": threshold,
        "max_refs_per_paper": max_refs
    }


@router.get("/{paper_id}/reference-tree")
async def get_reference_tree(
    paper_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get the tree of ingested papers starting from the given paper."""
    async def build_tree(pid: int, depth: int = 0) -> dict:
        result = await db.execute(select(Paper).filter(Paper.id == pid))
        paper = result.scalar_one_or_none()

        if not paper:
            return None

        # Get children
        children_result = await db.execute(
            select(Paper).filter(Paper.parent_id == pid)
        )
        children = children_result.scalars().all()

        return {
            "id": paper.id,
            "title": paper.title,
            "arxiv_id": paper.arxiv_id,
            "status": paper.status,
            "depth": paper.depth,
            "importance_score": paper.importance_score,
            "children": [await build_tree(c.id, depth + 1) for c in children]
        }

    tree = await build_tree(paper_id)
    return tree
