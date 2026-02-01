"""SQLAlchemy database models for Paperio."""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class Paper(Base):
    """Represents a research paper."""
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=True)
    authors = Column(Text, nullable=True)  # JSON list of authors
    abstract = Column(Text, nullable=True)
    arxiv_id = Column(String(50), nullable=True, index=True)
    url = Column(String(500), nullable=True)

    # Storage
    file_path = Column(String(500), nullable=True)
    parsed_content = Column(Text, nullable=True)  # Full text content
    images_json = Column(Text, nullable=True)  # JSON list of image info

    # Recursive ingestion tracking
    parent_id = Column(Integer, ForeignKey("papers.id"), nullable=True)
    depth = Column(Integer, default=0)
    importance_score = Column(Float, nullable=True)

    # Status: pending, parsing, parsed, extracting_refs, ready, error
    status = Column(String(50), default="pending")
    error_message = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    parent = relationship("Paper", remote_side=[id], backref="children")
    references = relationship("Reference", back_populates="paper", cascade="all, delete-orphan", foreign_keys="[Reference.paper_id]")
    summaries = relationship("Summary", back_populates="paper", cascade="all, delete-orphan")


class Reference(Base):
    """Represents a citation/reference from a paper."""
    __tablename__ = "references"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)

    # Raw citation text
    raw_citation = Column(Text, nullable=False)
    citation_number = Column(Integer, nullable=True)  # [1], [2], etc.

    # Parsed fields
    parsed_title = Column(String(500), nullable=True)
    parsed_authors = Column(Text, nullable=True)  # JSON list
    parsed_year = Column(Integer, nullable=True)
    parsed_venue = Column(String(300), nullable=True)

    # ArXiv matching
    arxiv_url = Column(String(500), nullable=True)
    arxiv_id = Column(String(50), nullable=True)
    confidence_score = Column(Float, nullable=True)  # 0-1 fuzzy match score

    # Importance and ingestion
    importance_score = Column(Float, nullable=True)  # 0-10 from LLM
    importance_reason = Column(Text, nullable=True)
    ingested = Column(Boolean, default=False)
    child_paper_id = Column(Integer, ForeignKey("papers.id"), nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    paper = relationship("Paper", back_populates="references", foreign_keys=[paper_id])
    child_paper = relationship("Paper", foreign_keys=[child_paper_id])


class Summary(Base):
    """Represents a generated summary of a paper."""
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)

    prompt_used = Column(Text, nullable=False)
    prompt_name = Column(String(100), nullable=True)  # Optional friendly name
    content = Column(Text, nullable=False)

    # Model info
    provider = Column(String(50), nullable=False)
    model_used = Column(String(100), nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    paper = relationship("Paper", back_populates="summaries")


class Setting(Base):
    """Key-value settings storage."""
    __tablename__ = "settings"

    key = Column(String(100), primary_key=True)
    value = Column(JSON, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Default summarization prompts
DEFAULT_PROMPTS = [
    {
        "name": "Comprehensive Summary",
        "prompt": "Provide a comprehensive summary of this research paper including: 1) Main contributions and novelty, 2) Methodology and approach, 3) Key findings and results, 4) Limitations and future work. Be thorough but concise."
    },
    {
        "name": "Technical Innovations",
        "prompt": "Extract and explain the key technical innovations presented in this paper. Compare them to prior work mentioned in the paper and highlight what makes this approach different or better. Focus on the technical details."
    },
    {
        "name": "Non-Expert Summary",
        "prompt": "Summarize this research paper for a non-expert audience. Explain: 1) What problem does this paper address and why is it important? 2) What solution do the authors propose? 3) What are the main results? 4) Why should someone care about this work? Avoid jargon and use simple language."
    }
]
