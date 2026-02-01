"""Main FastAPI application for Paperio."""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from db import init_db
from api.routes import papers, references, summaries, settings as settings_routes, services
from api.websocket import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print("Initializing Paperio...")

    # Create storage directories
    os.makedirs(settings.papers_dir, exist_ok=True)
    os.makedirs(settings.images_dir, exist_ok=True)
    os.makedirs(settings.summaries_dir, exist_ok=True)

    # Initialize database
    init_db()
    print(f"Database initialized at {settings.sqlite_db}")

    yield

    # Shutdown
    print("Shutting down Paperio...")


# Create FastAPI app
app = FastAPI(
    title="Paperio",
    description="AI-Powered Research Paper Ingestion System",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for LAN access
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(papers.router, prefix="/api/papers", tags=["Papers"])
app.include_router(references.router, prefix="/api/papers", tags=["References"])
app.include_router(summaries.router, prefix="/api", tags=["Summaries"])
app.include_router(settings_routes.router, prefix="/api/settings", tags=["Settings"])
app.include_router(services.router, prefix="/api/services", tags=["Remote Services"])
app.include_router(ws_router, prefix="/ws", tags=["WebSocket"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Paperio",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}
