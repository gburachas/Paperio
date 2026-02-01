# Copilot instructions for Paperio

## Big picture architecture
- Backend is FastAPI with SQLite; app wiring is in backend/main.py and models in backend/db/models.py.
- Primary pipeline: upload/URL -> PDF parsing -> reference extraction -> arXiv matching -> importance ranking -> optional recursive ingestion. See backend/api/routes/papers.py, references.py, services/pdf_parser.py, reference_extractor.py, arxiv_search.py, recursive_ingestion.py.
- Summaries use LLM providers via services/ai_providers/* with provider/model chosen from DB settings (settings table) and defaults in backend/config.py.
- Real-time progress is sent over WebSockets via backend/api/websocket.py; recursive ingestion pushes updates through get_manager().
- Frontend is React + Vite + React Query; API client is frontend/src/api/client.ts, hooks in frontend/src/hooks/usePapers.ts, UI in frontend/src/components/*.

## Data & storage conventions
- Data is stored under data/ (mounted to /app/data in Docker). SQLite DB is /app/data/papers.db; parsed PDFs in /app/data/papers, images in /app/data/images, summaries in /app/data/summaries.
- Paper status values are strings like pending, downloading, parsing, parsed, extracting_refs, ready, error; UI badges in frontend/src/components/PaperList.tsx depend on these.

## Backend patterns to follow
- API routes use async SQLAlchemy sessions (dependency in backend/db/database.py).
- Background tasks create a separate sync SQLAlchemy engine/session inside the task (see process_paper in backend/api/routes/papers.py and extract in references.py).
- Provider selection uses DB settings keys active_provider and active_model; fall back to defaults in backend/config.py (see backend/services/ai_providers/__init__.py).
- Optional remote services (vectorstore/embeddings/ollama) are stored in DB settings and checked via health endpoints (backend/api/routes/services.py).

## Frontend patterns to follow
- Use React Query for fetch/mutations and invalidate relevant query keys (frontend/src/hooks/usePapers.ts).
- WebSocket progress uses /ws/progress (frontend/src/hooks/useWebSocket.ts) and is displayed by ProgressTracker.
- API base is /api; Vite dev proxy and nginx reverse proxy handle /api and /ws (frontend/vite.config.ts, frontend/nginx.conf).

## Developer workflows
- Docker: docker-compose up -d builds backend/frontend; nginx proxies /api and /ws to backend.
- Local dev:
  - Backend: python -m venv venv && source venv/bin/activate && pip install -r requirements.txt && uvicorn main:app --reload --port 8000
  - Frontend: npm install && npm run dev (Vite proxies to backend)
- API docs are at /docs when backend is running.
