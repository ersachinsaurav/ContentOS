# ContentOS

Local AI content generation platform. Generate social media posts using 100% local, open-source models. No cloud APIs. No data leaves your machine.

## Features

- **Multi-Platform**: LinkedIn, Twitter/X, Instagram
- **Smart Model Selection**: Auto-selects models based on content tone
- **Image Generation**: Optional AI images via Stable Diffusion
- **Memory Efficient**: Models auto-unload after inactivity
- **Management UI**: Start/stop services from browser

## Port Configuration

Ports are configured in `.env` file in the project root:

```bash
PORT_BACKEND=5221
PORT_OLLAMA=5222
PORT_SD_WEBUI=5223
PORT_FRONTEND=5224
```

| Service | Default Port | Description |
|---------|--------------|-------------|
| Backend | 5221 | FastAPI server |
| Ollama | 5222 | Text/LLM generation |
| SD WebUI | 5223 | Image generation |
| Frontend | 5224 | React dashboard |

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- [Ollama](https://ollama.ai)
- [Stable Diffusion WebUI](https://github.com/AUTOMATIC1111/stable-diffusion-webui) (optional)

### Installation

```bash
git clone https://github.com/ersachinsaurav/ContentOS.git
cd ContentOS
cp .env.example .env

# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..

# Frontend
cd frontend
npm install
cd ..

# Pull models
OLLAMA_HOST=0.0.0.0:5222 ollama pull mistral:7b
OLLAMA_HOST=0.0.0.0:5222 ollama pull llama3:8b
OLLAMA_HOST=0.0.0.0:5222 ollama pull qwen2.5:7b
```

### Run

```bash
./scripts/launch.sh        # Start all
./scripts/kill-contentos.sh # Stop all
```

### Generate Content

```bash
curl -X POST http://localhost:5221/generate \
  -H "Content-Type: application/json" \
  -d '{"platform": "linkedin", "topic": "AI trends", "tone": "professional"}'
```

## API

Swagger UI: http://localhost:5221/docs

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/generate` | POST | Generate content |
| `/health` | GET | Health check |
| `/management/status` | GET | Service status |
| `/management/ollama/start` | POST | Start Ollama |
| `/management/sd/start` | POST | Start SD WebUI |

## Model Selection

| Tone | Model | Use Case |
|------|-------|----------|
| professional | mistral:7b | Business content |
| casual | mistral:7b | Friendly posts |
| creative | llama3:8b | Storytelling |
| analytical | qwen2.5:7b | Data-driven content |

## Project Structure

```
ContentOS/
├── backend/                  # FastAPI server
├── frontend/                 # React dashboard
├── scripts/                  # Launch scripts
├── stable-diffusion-webui/   # SD WebUI (optional)
├── logs/                     # Service logs
├── .env                      # Configuration (from .env.example)
├── .env.example              # Configuration template
├── ARCHITECTURE.md           # Technical architecture
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

For detailed technical architecture, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Logs

All logs in `logs/`:
- `backend.log`
- `frontend.log`
- `ollama.log`
- `sd_webui.log`

## Configuration

```bash
cp .env.example .env
```

All configuration is centralized in the root `.env` file. See `.env.example` for available options.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md)

## Author

**Sachin Saurav** - [GitHub](https://github.com/ersachinsaurav)

## License

MIT - See [LICENSE](LICENSE)
