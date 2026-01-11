"""
Image Engine
=============
Stable Diffusion WebUI client for image generation.

This is INFRASTRUCTURE - it just calls SD WebUI.
The orchestrator decides WHAT to call with.

Features:
- Platform-specific image sizes
- Quality-focused negative prompts

Note: Automatic1111 WebUI handles ALL model loading/unloading internally.
      We don't add any custom memory management - just call the API.
"""

import base64
import logging
import uuid
from pathlib import Path
from typing import Literal

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class ImageEngine:
    """
    Async client for Stable Diffusion WebUI.

    Backend controls:
    - Which model
    - Image size (max 768x768 for performance)
    - Steps
    - CFG scale

    Note: Model lifecycle is managed entirely by Automatic1111 WebUI.
    """

    def __init__(self):
        self.base_url = settings.SD_URL
        self.timeout = settings.SD_TIMEOUT
        self.output_dir = Path(settings.OUTPUT_DIR)
        self.output_dir.mkdir(exist_ok=True)

    async def generate(
        self,
        prompt: str,
        platform: str,
        tone: Literal["professional", "casual", "creative", "analytical"] = "professional"
    ) -> str:
        """
        Generate image using Stable Diffusion.

        Args:
            prompt: Image description (built by orchestrator)
            platform: Target platform (affects aspect ratio)
            tone: Affects model selection

        Returns:
            Path to saved image
        """
        # Backend decides model based on tone
        if tone == "creative":
            cfg_scale = 7.0
        else:
            cfg_scale = 7.5

        # Platform-specific sizes (within 768x768 limit)
        if platform == "instagram":
            width, height = 768, 768  # Square
        elif platform == "twitter":
            width, height = 768, 512  # Wide
        else:  # linkedin
            width, height = 768, 576  # Slightly wide

        # Default negative prompt for quality
        negative_prompt = (
            "low quality, blurry, distorted, ugly, watermark, "
            "text, logo, worst quality, jpeg artifacts"
        )

        payload = {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "width": width,
            "height": height,
            "steps": settings.SD_STEPS,
            "cfg_scale": cfg_scale,
            "sampler_name": "DPM++ 2M Karras",
            "batch_size": 1,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/sdapi/v1/txt2img",
                json=payload
            )
            response.raise_for_status()
            data = response.json()

        # Save image
        images = data.get("images", [])
        if not images:
            raise ValueError("No image generated")

        # Decode and save
        image_data = base64.b64decode(images[0])
        filename = f"{platform}_{uuid.uuid4().hex[:8]}.png"
        filepath = self.output_dir / filename

        with open(filepath, "wb") as f:
            f.write(image_data)

        logger.info(f"Image generated: {filepath}")

        return str(filepath)

    async def health_check(self) -> bool:
        """Check if SD WebUI is running"""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/sdapi/v1/sd-models")
                return response.status_code == 200
        except Exception:
            return False
