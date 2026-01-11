# ContentOS Architecture

Technical overview of the ContentOS local AI content generation platform.

## System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         ContentOS                                   │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────────────┐ │
│  │   Frontend   │────▶│   Backend    │────▶│   AI Services        │ │
│  │   (React)    │     │   (FastAPI)  │     │                      │ │
│  │   :5224      │     │   :5221      │     │  ┌────────────────┐  │ │
│  └──────────────┘     └──────────────┘     │  │ Ollama :5222   │  │ │
│                              │             │  │ (Text/LLM)     │  │ │
│                              │             │  └────────────────┘  │ │
│                              │             │  ┌────────────────┐  │ │
│                              │             │  │ SD WebUI :5223 │  │ │
│                              │             │  │ (Images)       │  │ │
│                              │             │  └────────────────┘  │ │
│                              ▼             └────────────────────-─┘ │
│                       ┌──────────────-┐                             │
│                       │  Orchestrator │                             │
│                       │  (AI Logic)   │                             │
│                       └──────────────-┘                             │
└─────────────────────────────────────────────────────────────────────┘
```

## Components

### Frontend (React + Vite)

**Purpose**: Management dashboard for monitoring and controlling services.

**Key Features**:
- Service status monitoring (Backend, Ollama, SD WebUI)
- Start/stop services via API
- LLM model management (load/unload)
- Resource usage display

**Tech Stack**:
- React 18
- Vite (build tool)
- Axios (HTTP client)
- CSS (no framework)

### Backend (FastAPI)

**Purpose**: Central API server that orchestrates all AI operations.

**Key Responsibilities**:
- Content generation endpoint (`/generate`)
- Service management endpoints
- Model selection logic
- Health monitoring

**Directory Structure**:
```
backend/
├── app/
│   ├── main.py           # FastAPI app, CORS, lifespan
│   ├── config.py         # Settings from .env
│   ├── router.py         # /generate endpoint
│   ├── orchestrator.py   # AI orchestration logic
│   ├── schemas.py        # Pydantic models
│   ├── engines/
│   │   ├── ollama.py     # Ollama client
│   │   └── stable_diffusion.py  # SD WebUI client
│   ├── routes/
│   │   └── management.py # Service control endpoints
│   ├── prompts/          # Prompt templates
│   └── postprocess/      # Output formatters
└── outputs/              # Generated images
```

### Orchestrator

**Purpose**: Central brain that decides which models to use and how to generate content.

**Flow**:
```
Request → Validate → Select Model → Generate Text → (Optional) Generate Image → Format → Response
```

**Model Selection Logic**:
| Tone | Model | Reasoning |
|------|-------|-----------|
| professional | mistral:7b | Formal, structured output |
| casual | mistral:7b | Balanced tone |
| creative | llama3:8b | More imaginative |
| analytical | qwen2.5:7b | Logical, data-focused |

### Ollama (Text Generation)

**Purpose**: Local LLM inference server.

**Integration**:
- REST API at `http://localhost:5222`
- Models auto-load on first request
- Configurable keep-alive for memory management

**Key Endpoints Used**:
- `POST /api/generate` - Text generation
- `GET /api/tags` - List available models
- `GET /api/ps` - Running models

### Stable Diffusion WebUI (Image Generation)

**Purpose**: Local image generation using Stable Diffusion models.

**Integration**:
- AUTOMATIC1111 WebUI with API enabled
- REST API at `http://localhost:5223`
- Model management handled by WebUI itself

**Key Endpoints Used**:
- `POST /sdapi/v1/txt2img` - Generate image from text
- `GET /sdapi/v1/sd-models` - List available models

## Data Flow

### Content Generation Request

```
1. User Request
   POST /generate
   {
     "platform": "linkedin",
     "topic": "AI trends",
     "tone": "professional",
     "include_image": true
   }

2. Backend Processing
   ├── Validate request (Pydantic)
   ├── Select LLM model (based on tone)
   ├── Load prompt template (based on platform)
   └── Call Orchestrator

3. Orchestrator
   ├── Build prompt with context
   ├── Call Ollama for text
   ├── Parse generated text
   ├── If include_image:
   │   ├── Generate image prompt
   │   └── Call SD WebUI
   └── Format response

4. Response
   {
     "text": "Generated post content...",
     "image_url": "/outputs/linkedin_abc123.png",
     "model_used": "mistral:7b",
     "platform": "linkedin"
   }
```

## Configuration

All configuration flows from a single `.env` file in the project root:

```
.env
 │
 ├─▶ Backend (config.py)
 │    └─▶ Reads PORT_*, model settings
 │
 ├─▶ Frontend (vite.config.js)
 │    └─▶ Reads PORT_FRONTEND, PORT_BACKEND for proxy
 │
 ├─▶ Scripts (launch.sh, kill-contentos.sh)
 │    └─▶ Reads all PORT_* for service management
 │
 └─▶ SD WebUI (webui-user.sh)
      └─▶ Reads PORT_SD_WEBUI
```

## Memory Management

**Challenge**: AI models consume significant RAM/VRAM.

**Solutions**:
1. **Ollama Keep-Alive**: Models auto-unload after inactivity (default: 30s)
2. **On-Demand Loading**: Models only load when needed
3. **Single Instance**: Scripts prevent duplicate service instances
4. **Graceful Shutdown**: `kill-contentos.sh` properly terminates all processes

## Security Considerations

1. **Local-Only**: All AI inference runs locally, no data leaves machine
2. **No Auth Required**: Designed for single-user local development
3. **CORS**: Restricted in production mode
4. **No Secrets**: `.env` contains only port/config, no API keys needed

## Extending ContentOS

### Adding a New Platform

1. Create prompt template in `backend/app/prompts/`
2. Add platform to `schemas.py` Platform enum
3. Update orchestrator to handle new platform

### Adding a New Model

1. Pull model with Ollama: `ollama pull model:tag`
2. Add to `config.py` settings
3. Update model selection logic in orchestrator

### Adding a New Tone

1. Add tone to `schemas.py` Tone enum
2. Map tone to model in orchestrator
3. Adjust prompt templates if needed

## Performance Notes

- **Cold Start**: First request loads model (~5-10s)
- **Warm Requests**: Subsequent requests are fast (~1-3s for text)
- **Image Generation**: ~10-30s depending on model and settings
- **Memory**: Expect 4-8GB RAM for text, 8-16GB for SD WebUI

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| Slow first response | Model loading | Pre-load with `/management/models/{name}/start` |
| Out of memory | Too many models | Stop unused models, reduce batch size |
| Port conflict | Service already running | Check with `lsof -i :PORT` |
| SD WebUI not responding | Wrong port | Check `.env` and `webui-user.sh` |
