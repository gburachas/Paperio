# Paperio

AI-Powered Research Paper Ingestion System with visual PDF parsing, reference extraction, and recursive paper ingestion.

## Features

- **Visual PDF Parsing**: Extract text, images, and graphs from research PDFs using PyMuPDF
- **Multi-Provider AI Support**: Switch between OpenAI, Anthropic Claude, Google AI Studio, or local Ollama
- **Multimodal Image Description**: Use vision-capable LLMs to describe figures and graphs
- **Reference Extraction**: Parse citations and find arXiv URLs with fuzzy matching
- **Recursive Ingestion**: Automatically download and process important referenced papers
- **LLM-based Importance Ranking**: AI ranks references by importance to the main paper
- **Paper Summarization**: Generate summaries using customizable prompts
- **Remote Service Integration**: Optional vector store, embedding service, and local LLM support
- **LAN-accessible Web UI**: Access from any device on your network

## Quick Start

### Prerequisites

- Docker and Docker Compose
- At least one AI API key (OpenAI, Anthropic, or Google AI)

### Setup

1. Clone and enter the directory:
   ```bash
   cd paperio
   ```

2. Create your configuration:
   ```bash
   cp .env.example .env
   ```

3. Edit `.env` and add your API keys:
   ```env
   OPENAI_API_KEY=sk-...
   ANTHROPIC_API_KEY=sk-ant-...
   GOOGLE_AI_API_KEY=...
   ```

4. Start the application:
   ```bash
   docker-compose up -d
   ```

5. Open http://localhost:3000 in your browser

### LAN Access

To access Paperio from other devices on your network, use your machine's IP address:
- Find your IP: `hostname -I` (Linux) or `ipconfig` (Windows)
- Access: `http://YOUR_IP:3000`

## Usage

### Uploading Papers

1. **PDF Upload**: Drag and drop a PDF file or click to browse
2. **arXiv URL**: Paste an arXiv URL (e.g., `https://arxiv.org/abs/2301.12345`)

### Processing Pipeline

1. **Parsing**: The PDF is parsed to extract text and images
2. **Reference Extraction**: Citations are identified and parsed
3. **arXiv Matching**: Fuzzy matching finds arXiv URLs for references
4. **Importance Ranking**: LLM ranks each reference (0-10)
5. **Recursive Ingestion**: High-importance papers are automatically downloaded

### Summarization

Three default prompts are provided:
- **Comprehensive Summary**: Full overview of the paper
- **Technical Innovations**: Focus on technical contributions
- **Non-Expert Summary**: Simplified explanation for general audience

You can also create custom prompts.

## Configuration

### AI Providers

Configure in Settings or via environment:

| Provider | Env Variable | Vision Support |
|----------|--------------|----------------|
| OpenAI | `OPENAI_API_KEY` | GPT-4o, GPT-4 Turbo |
| Anthropic | `ANTHROPIC_API_KEY` | Claude 3+ models |
| Google | `GOOGLE_AI_API_KEY` | Gemini 1.5+ |
| Ollama | `OLLAMA_URL` | LLaVA, etc. |

### Ingestion Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `MAX_DEPTH` | 3 | Maximum recursion depth |
| `IMPORTANCE_THRESHOLD` | 7 | Min score to ingest (0-10) |
| `MAX_REFS_PER_PAPER` | 5 | Max references per paper |

### Remote Services (Optional)

Configure in the Services panel:

- **Vector Store**: REST API for semantic search (Qdrant/Chroma compatible)
- **Embedding Service**: Generate embeddings (OpenAI-compatible API)
- **Ollama**: Local LLM server (default: `http://localhost:11434`)

## Development

### Running Locally

Backend:
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

### Project Structure

```
paperio/
├── backend/
│   ├── api/routes/      # API endpoints
│   ├── services/        # Core services
│   │   ├── ai_providers/  # AI provider implementations
│   │   ├── pdf_parser.py
│   │   ├── arxiv_search.py
│   │   └── ...
│   └── db/              # Database models
├── frontend/
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── hooks/       # Custom hooks
│   │   └── api/         # API client
│   └── ...
└── data/                # Persistent storage
```

## API Documentation

When running, visit http://localhost:8000/docs for the interactive API documentation (Swagger UI).

### Key Endpoints

- `POST /api/papers/upload` - Upload PDF
- `POST /api/papers/url` - Submit arXiv URL
- `POST /api/papers/{id}/extract-references` - Extract references
- `POST /api/papers/{id}/references/find-arxiv` - Find arXiv URLs
- `POST /api/papers/{id}/references/ingest` - Start recursive ingestion
- `POST /api/papers/{id}/summarize` - Generate summary
- `GET /api/settings/providers` - List AI providers
- `PUT /api/settings/active` - Set active provider/model

## Troubleshooting

### Common Issues

**PDF parsing fails**
- Ensure the PDF is not encrypted or password-protected
- Some scanned PDFs may have limited text extraction

**arXiv matching finds wrong papers**
- Titles may differ between arXiv and published versions
- Lower the confidence threshold if needed

**Ollama connection fails**
- Ensure Ollama is running: `ollama serve`
- Check the URL in Services configuration
- For Docker, use `host.docker.internal:11434`

**Rate limiting**
- AI API calls may be rate-limited
- Consider using local Ollama for heavy processing

## License

MIT License
