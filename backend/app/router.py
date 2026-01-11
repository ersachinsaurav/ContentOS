"""
API Router
===========
HTTP endpoints.

Routes are THIN:
- Validate input (via Pydantic)
- Call orchestrator
- Return response

Routes do NOT:
- Know about models
- Build prompts
- Process text/images

All logic is in the orchestrator.
"""

from fastapi import APIRouter, HTTPException

from app.schemas import GenerateRequest, GenerateResponse, HealthResponse
from app.orchestrator import get_orchestrator


router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Check if AI services are available.

    Returns status of:
    - Ollama (text generation)
    - Stable Diffusion (image generation)
    """
    orchestrator = get_orchestrator()
    health = await orchestrator.health_check()

    if health["ollama"] and health["stable_diffusion"]:
        status = "healthy"
    elif health["ollama"] or health["stable_diffusion"]:
        status = "degraded"
    else:
        status = "unhealthy"

    return HealthResponse(
        status=status,
        ollama=health["ollama"],
        stable_diffusion=health["stable_diffusion"]
    )


@router.post("/generate", response_model=GenerateResponse, tags=["Content Generation"])
async def generate_content(request: GenerateRequest):
    """
    Generate social media content.

    Request:
    - platform: linkedin | instagram | twitter
    - topic: what to write about
    - tone: professional | casual | creative
    - include_image: whether to generate image

    Response:
    - caption: generated text
    - image_path: path to image (if requested)
    - platform: confirms platform

    Backend decides:
    - Which model to use
    - What prompt to use
    - How to post-process

    This API is STABLE - do not change contract.
    """
    orchestrator = get_orchestrator()

    try:
        return await orchestrator.generate(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Log error internally, return generic message
        raise HTTPException(
            status_code=500,
            detail=f"Generation failed: {str(e)}"
        )

