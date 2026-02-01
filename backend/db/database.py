"""Database connection and session management."""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from config import settings


# Ensure data directory exists
os.makedirs(os.path.dirname(settings.sqlite_db), exist_ok=True)

# Create sync engine for migrations
engine = create_engine(
    f"sqlite:///{settings.sqlite_db}",
    connect_args={"check_same_thread": False}
)

# Create async engine for API operations
async_engine = create_async_engine(
    f"sqlite+aiosqlite:///{settings.sqlite_db}",
    connect_args={"check_same_thread": False}
)

# Session factories
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
AsyncSessionLocal = sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def get_db():
    """Dependency for getting async database sessions."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def init_db():
    """Initialize the database with all tables."""
    from .models import Base
    Base.metadata.create_all(bind=engine)
