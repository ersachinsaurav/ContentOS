"""
Orchestrator
=============
The BRAIN of the operation.

This module:
1. Receives requests
2. Builds prompts
3. Calls engines (text, image)
4. Post-processes
5. Returns response

The orchestrator makes ALL decisions about:
- Which prompt template to use
- What model parameters to set
- How to post-process

Routes are THIN - they just call the orchestrator.
"""

from pathlib import Path
from typing import Optional

from app.config import settings
from app.engines import TextEngine, ImageEngine
from app.postprocess import format_caption
from app.schemas import GenerateRequest, GenerateResponse


# Load prompt templates
PROMPTS_DIR = Path(__file__).parent / "prompts"


def load_prompt(platform: str) -> str:
    """Load prompt template for platform"""
    template_path = PROMPTS_DIR / f"{platform}.txt"
    if template_path.exists():
        return template_path.read_text()
    raise ValueError(f"No prompt template for platform: {platform}")


def load_image_prompt_template() -> str:
    """Load image prompt template"""
    template_path = PROMPTS_DIR / "image_prompt.txt"
    if template_path.exists():
        return template_path.read_text()
    return "Create a professional image for: {content}"


class Orchestrator:
    """
    Content generation orchestrator.

    Flow:
    1. Request comes in (platform, topic, tone)
    2. Build text prompt from template
    3. Call text engine (Ollama)
    4. Format text
    5. If image requested:
       a. Build image prompt
       b. Call image engine (SD)
    6. Return response
    """

    def __init__(self):
        self.text_engine = TextEngine()
        self.image_engine = ImageEngine()

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        """
        Main generation flow.

        One text generation at a time.
        One image generation at a time.
        No batch jobs.

        Model selection:
        - If request.model is provided, uses that model (override)
        - Otherwise, auto-selects based on tone
        """
        # Step 1: Build text prompt
        template = load_prompt(request.platform)
        prompt = template.format(
            topic=request.topic,
            tone=request.tone
        )

        # Step 2: Generate text (ONE at a time)
        # Pass model_override if provided in request
        raw_caption = await self.text_engine.generate(
            prompt=prompt,
            tone=request.tone,
            model_override=request.model  # None if not provided, uses tone-based selection
        )

        # Step 3: Post-process text
        caption = format_caption(raw_caption, request.platform)

        # Step 4: Generate image if requested (ONE at a time)
        image_path: Optional[str] = None
        if request.include_image:
            # Build image prompt from generated caption
            image_template = load_image_prompt_template()
            image_prompt_request = image_template.format(
                content=caption[:200],  # Use first 200 chars
                platform=request.platform
            )

            # Generate image prompt using text engine (uses same model override)
            image_prompt = await self.text_engine.generate(
                prompt=image_prompt_request,
                tone=request.tone,
                model_override=request.model
            )

            # Generate actual image
            image_path = await self.image_engine.generate(
                prompt=image_prompt,
                platform=request.platform,
                tone=request.tone
            )

        return GenerateResponse(
            caption=caption,
            image_path=image_path,
            platform=request.platform
        )

    async def health_check(self) -> dict:
        """Check all engines"""
        return {
            "ollama": await self.text_engine.health_check(),
            "stable_diffusion": await self.image_engine.health_check()
        }

    async def get_available_models(self) -> dict:
        """Get available models from all providers"""
        llm_models = []
        image_models = []

        # Get LLM models
        try:
            if await self.text_engine.health_check():
                # Try to get models from Ollama
                import httpx
                async with httpx.AsyncClient(timeout=5) as client:
                    response = await client.get(f"{settings.OLLAMA_URL}/api/tags")
                    if response.status_code == 200:
                        data = response.json()
                        llm_models = [m.get("name", "") for m in data.get("models", [])]
        except Exception:
            pass

        # Get Image models
        try:
            if await self.image_engine.health_check():
                # Try to get models from SD WebUI
                import httpx
                async with httpx.AsyncClient(timeout=5) as client:
                    response = await client.get(f"{settings.SD_URL}/sdapi/v1/sd-models")
                    if response.status_code == 200:
                        data = response.json()
                        if isinstance(data, list):
                            image_models = [m.get("model_name", "") for m in data]
        except Exception:
            pass

        return {
            "llm": {
                "configured": {
                    "default": settings.OLLAMA_MODEL_DEFAULT,
                    "creative": settings.OLLAMA_MODEL_CREATIVE,
                    "analytical": settings.OLLAMA_MODEL_ANALYTICAL
                },
                "available": llm_models
            },
            "image": {
                "note": "Model selection managed by AUTOMATIC1111 WebUI",
                "available": image_models
            }
        }


# Singleton
_orchestrator: Optional[Orchestrator] = None


def get_orchestrator() -> Orchestrator:
    """Get or create orchestrator instance"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator

