"""
ContentOS Backend
==================
Content generation engine using local AI models.
Ports are configured via the root .env file.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.router import router
from app.routes.management import router as management_router
from app.orchestrator import get_orchestrator


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown"""
    print("Starting ContentOS Backend...")
    print(f"  Ollama: {settings.OLLAMA_URL}")
    print(f"  SD WebUI: {settings.SD_URL}")

    # Check health on startup
    orchestrator = get_orchestrator()
    health = await orchestrator.health_check()

    if not health["ollama"]:
        print(f"[WARN] Ollama is not running (port {settings.PORT_OLLAMA})")
    else:
        print("[OK] Ollama is ready")

    if not health["stable_diffusion"]:
        print(f"[WARN] SD WebUI is not running (port {settings.PORT_SD_WEBUI})")
    else:
        print("[OK] SD WebUI is ready")

    # Create output directory
    os.makedirs(settings.OUTPUT_DIR, exist_ok=True)

    yield

    print("Shutting down ContentOS Backend...")


app = FastAPI(
    title="ContentOS",
    description="Local AI content generation platform. API docs available at /docs",
    version="1.0.0",
    lifespan=lifespan,
    redoc_url=None,  # Disable ReDoc, keep only Swagger
)


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else [f"http://localhost:{settings.PORT_FRONTEND}"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Serve generated images
outputs_dir = Path(settings.OUTPUT_DIR)
outputs_dir.mkdir(exist_ok=True)
app.mount("/outputs", StaticFiles(directory=str(outputs_dir)), name="outputs")


# Include routers
app.include_router(router)
app.include_router(management_router)


# Root
@app.get("/")
async def root():
    """API info"""
    return {
        "name": "ContentOS",
        "version": "1.0.0",
        "endpoints": {
            "generate": "POST /generate",
            "health": "GET /health"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
