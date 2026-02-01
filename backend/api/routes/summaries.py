"""Summarization endpoints."""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from db import get_db, Paper, Summary, DEFAULT_PROMPTS
from config import settings


router = APIRouter()


class SummarizeRequest(BaseModel):
    """Request for summarization."""
    prompt: str
    prompt_name: Optional[str] = None


class PromptRequest(BaseModel):
    """Request for adding a custom prompt."""
    name: str
    prompt: str


@router.get("/prompts")
async def get_prompts():
    """Get default summarization prompts."""
    return DEFAULT_PROMPTS


@router.post("/prompts")
async def add_prompt(request: PromptRequest, db: AsyncSession = Depends(get_db)):
    """Add a custom prompt."""
    from db import Setting
    import json

    # Get existing custom prompts
    result = await db.execute(
        select(Setting).filter(Setting.key == "custom_prompts")
    )
    setting = result.scalar_one_or_none()

    if setting:
        prompts = setting.value
        prompts.append({"name": request.name, "prompt": request.prompt})
        setting.value = prompts
    else:
        new_setting = Setting(
            key="custom_prompts",
            value=[{"name": request.name, "prompt": request.prompt}]
        )
        db.add(new_setting)

    await db.commit()
    return {"message": "Prompt added successfully"}


@router.get("/prompts/custom")
async def get_custom_prompts(db: AsyncSession = Depends(get_db)):
    """Get custom prompts."""
    from db import Setting

    result = await db.execute(
        select(Setting).filter(Setting.key == "custom_prompts")
    )
    setting = result.scalar_one_or_none()

    if setting:
        return setting.value
    return []


@router.post("/papers/{paper_id}/summarize")
async def summarize_paper(
    paper_id: int,
    request: SummarizeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Generate a summary of a paper using the given prompt."""
    result = await db.execute(select(Paper).filter(Paper.id == paper_id))
    paper = result.scalar_one_or_none()

    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    if not paper.parsed_content:
        raise HTTPException(status_code=400, detail="Paper has not been parsed yet")

    async def generate_summary():
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from services.ai_providers import get_ai_provider

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        with Session() as session:
            paper_record = session.query(Paper).filter(Paper.id == paper_id).first()
            if not paper_record:
                return

            try:
                provider = await get_ai_provider()
                model = settings.default_model

                # Build full prompt
                full_prompt = f"""{request.prompt}

Paper Title: {paper_record.title or 'Unknown'}

Paper Content:
{paper_record.parsed_content[:30000]}"""  # Limit content length

                response = await provider.generate_text(full_prompt)

                summary = Summary(
                    paper_id=paper_id,
                    prompt_used=request.prompt,
                    prompt_name=request.prompt_name,
                    content=response,
                    provider=settings.default_ai_provider,
                    model_used=model
                )
                session.add(summary)
                session.commit()

            except Exception as e:
                print(f"Error generating summary: {e}")

    background_tasks.add_task(generate_summary)

    return {"message": "Summary generation started", "paper_id": paper_id}


@router.get("/papers/{paper_id}/summaries")
async def get_summaries(paper_id: int, db: AsyncSession = Depends(get_db)):
    """Get all summaries for a paper."""
    result = await db.execute(
        select(Summary)
        .filter(Summary.paper_id == paper_id)
        .order_by(Summary.created_at.desc())
    )
    summaries = result.scalars().all()

    return [
        {
            "id": s.id,
            "prompt_name": s.prompt_name,
            "prompt_used": s.prompt_used,
            "content": s.content,
            "provider": s.provider,
            "model_used": s.model_used,
            "created_at": s.created_at.isoformat() if s.created_at else None
        }
        for s in summaries
    ]


@router.delete("/summaries/{summary_id}")
async def delete_summary(summary_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a summary."""
    result = await db.execute(select(Summary).filter(Summary.id == summary_id))
    summary = result.scalar_one_or_none()

    if not summary:
        raise HTTPException(status_code=404, detail="Summary not found")

    await db.delete(summary)
    await db.commit()

    return {"message": "Summary deleted successfully"}
