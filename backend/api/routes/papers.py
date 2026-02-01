"""Paper upload and management endpoints."""
import os
import re
import aiofiles
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from db import get_db, Paper
from config import settings
from services.pdf_parser import PDFParser
from services.paper_downloader import download_arxiv_paper


router = APIRouter()


class PaperURLRequest(BaseModel):
    """Request body for submitting a paper URL."""
    url: str
    depth: int = 0
    parent_id: Optional[int] = None


class PaperResponse(BaseModel):
    """Paper response model."""
    id: int
    title: Optional[str]
    authors: Optional[str]
    abstract: Optional[str]
    arxiv_id: Optional[str]
    url: Optional[str]
    status: str
    depth: int
    importance_score: Optional[float]
    created_at: str
    has_images: bool
    reference_count: int

    class Config:
        from_attributes = True


async def process_paper(paper_id: int, file_path: str, db_url: str):
    """Background task to process a paper."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db import Paper

    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)

    with Session() as session:
        paper = session.query(Paper).filter(Paper.id == paper_id).first()
        if not paper:
            return

        try:
            paper.status = "parsing"
            session.commit()

            # Parse PDF
            parser = PDFParser()
            result = parser.parse(file_path)

            paper.title = result.get("title", paper.title)
            paper.abstract = result.get("abstract")
            paper.parsed_content = result.get("text")
            paper.images_json = str(result.get("images", []))
            paper.status = "parsed"
            session.commit()

        except Exception as e:
            paper.status = "error"
            paper.error_message = str(e)
            session.commit()


@router.post("/upload")
async def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload a PDF file for processing."""
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Save file
    file_path = os.path.join(settings.papers_dir, file.filename)
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    # Create paper record
    paper = Paper(
        title=file.filename.replace('.pdf', ''),
        file_path=file_path,
        status="pending"
    )
    db.add(paper)
    await db.commit()
    await db.refresh(paper)

    # Start background processing
    background_tasks.add_task(
        process_paper,
        paper.id,
        file_path,
        f"sqlite:///{settings.sqlite_db}"
    )

    return {"id": paper.id, "status": "processing", "message": "Paper uploaded and processing started"}


@router.post("/url")
async def submit_paper_url(
    request: PaperURLRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Submit a paper URL (arXiv) for downloading and processing."""
    url = request.url

    # Extract arXiv ID if it's an arXiv URL
    arxiv_id = None
    arxiv_patterns = [
        r'arxiv\.org/abs/(\d+\.\d+)',
        r'arxiv\.org/pdf/(\d+\.\d+)',
        r'arxiv:(\d+\.\d+)',
    ]
    for pattern in arxiv_patterns:
        match = re.search(pattern, url)
        if match:
            arxiv_id = match.group(1)
            break

    # Create paper record
    paper = Paper(
        url=url,
        arxiv_id=arxiv_id,
        status="pending",
        depth=request.depth,
        parent_id=request.parent_id
    )
    db.add(paper)
    await db.commit()
    await db.refresh(paper)

    # Start background download and processing
    async def download_and_process():
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        with Session() as session:
            paper_record = session.query(Paper).filter(Paper.id == paper.id).first()
            if not paper_record:
                return

            try:
                paper_record.status = "downloading"
                session.commit()

                # Download paper
                file_path = await download_arxiv_paper(url, settings.papers_dir)
                paper_record.file_path = file_path
                session.commit()

                # Parse PDF
                paper_record.status = "parsing"
                session.commit()

                parser = PDFParser()
                result = parser.parse(file_path)

                paper_record.title = result.get("title", paper_record.title)
                paper_record.authors = str(result.get("authors", []))
                paper_record.abstract = result.get("abstract")
                paper_record.parsed_content = result.get("text")
                paper_record.images_json = str(result.get("images", []))
                paper_record.status = "parsed"
                session.commit()

            except Exception as e:
                paper_record.status = "error"
                paper_record.error_message = str(e)
                session.commit()

    background_tasks.add_task(download_and_process)

    return {
        "id": paper.id,
        "arxiv_id": arxiv_id,
        "status": "processing",
        "message": "Paper download and processing started"
    }


@router.get("")
async def list_papers(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """List all papers."""
    result = await db.execute(
        select(Paper)
        .order_by(Paper.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    papers = result.scalars().all()

    return [
        {
            "id": p.id,
            "title": p.title,
            "authors": p.authors,
            "arxiv_id": p.arxiv_id,
            "url": p.url,
            "status": p.status,
            "depth": p.depth,
            "importance_score": p.importance_score,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "parent_id": p.parent_id
        }
        for p in papers
    ]


@router.get("/{paper_id}")
async def get_paper(paper_id: int, db: AsyncSession = Depends(get_db)):
    """Get a paper by ID."""
    result = await db.execute(select(Paper).filter(Paper.id == paper_id))
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    # Count references
    from db import Reference
    ref_result = await db.execute(
        select(Reference).filter(Reference.paper_id == paper_id)
    )
    references = ref_result.scalars().all()

    return {
        "id": paper.id,
        "title": paper.title,
        "authors": paper.authors,
        "abstract": paper.abstract,
        "arxiv_id": paper.arxiv_id,
        "url": paper.url,
        "file_path": paper.file_path,
        "parsed_content": paper.parsed_content,
        "images": paper.images_json,
        "status": paper.status,
        "error_message": paper.error_message,
        "depth": paper.depth,
        "parent_id": paper.parent_id,
        "importance_score": paper.importance_score,
        "created_at": paper.created_at.isoformat() if paper.created_at else None,
        "updated_at": paper.updated_at.isoformat() if paper.updated_at else None,
        "reference_count": len(references)
    }


@router.delete("/{paper_id}")
async def delete_paper(paper_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a paper and its associated data."""
    result = await db.execute(select(Paper).filter(Paper.id == paper_id))
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    # Delete file if exists
    if paper.file_path and os.path.exists(paper.file_path):
        os.remove(paper.file_path)

    await db.delete(paper)
    await db.commit()

    return {"message": "Paper deleted successfully"}
