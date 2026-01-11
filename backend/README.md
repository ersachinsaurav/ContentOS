# ContentOS Backend

FastAPI backend for AI content generation.

## Port

Backend runs on port **5221** by default (configurable via `.env`).

## Quick Start

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 5221
```

## API Documentation

- **Swagger UI**: http://localhost:5221/docs
- **OpenAPI JSON**: http://localhost:5221/openapi.json

## Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/generate` | POST | Generate content |
| `/health` | GET | Health check |
| `/management/status` | GET | Service status |
| `/management/ollama/start` | POST | Start Ollama |
| `/management/sd/start` | POST | Start SD WebUI |

## Configuration

Configuration is managed via the root `.env` file (not in backend directory):

```bash
# From project root
cp .env.example .env
```

Port settings:
- `PORT_BACKEND` - Backend port (default: 5221)
- `PORT_OLLAMA` - Ollama port (default: 5222)
- `PORT_SD_WEBUI` - SD WebUI port (default: 5223)
- `PORT_FRONTEND` - Frontend port (default: 5224)

## Project Structure

```
backend/
├── app/
│   ├── main.py          # FastAPI app
│   ├── config.py        # Settings
│   ├── router.py        # Content generation routes
│   ├── orchestrator.py  # AI orchestration logic
│   ├── engines/         # LLM and image engines
│   ├── routes/          # API routes
│   ├── prompts/         # Prompt templates
│   └── postprocess/     # Output formatting
├── outputs/             # Generated images
└── requirements.txt
```

## License

MIT
