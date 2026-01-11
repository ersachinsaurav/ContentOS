"""
Text Engine
============
Ollama client for text generation.

This is INFRASTRUCTURE - it just calls Ollama.
The orchestrator decides WHAT to call with.

Features:
- Auto-unload after inactivity via keep_alive (saves RAM)
- Tone-based model selection
- Model override support
"""

import logging
from typing import Literal, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class TextEngine:
    """
    Async client for Ollama text generation.

    Backend controls:
    - Which model (via tone or explicit override)
    - Max tokens
    - Temperature
    - Keep alive (auto-unload after inactivity)
    """

    def __init__(self):
        self.base_url = settings.OLLAMA_URL
        self.timeout = settings.OLLAMA_TIMEOUT
        self.keep_alive = settings.OLLAMA_KEEP_ALIVE  # Auto-unload after inactivity

    async def generate(
        self,
        prompt: str,
        tone: Literal["professional", "casual", "creative", "analytical"] = "professional",
        model_override: Optional[str] = None
    ) -> str:
        """
        Generate text using Ollama.

        Args:
            prompt: The full prompt (built by orchestrator)
            tone: Affects temperature and default model selection
            model_override: If provided, uses this model instead of tone-based selection

        Returns:
            Generated text

        Note:
            Model auto-unloads after OLLAMA_KEEP_ALIVE (default: 30s) of inactivity.
            This saves memory when models are not in use.
        """
        # Determine temperature based on tone (always applies)
        if tone == "creative":
            default_model = settings.OLLAMA_MODEL_CREATIVE
            temperature = 0.9
        elif tone == "analytical":
            default_model = settings.OLLAMA_MODEL_ANALYTICAL
            temperature = 0.3  # Lower temp for precise reasoning
        elif tone == "casual":
            default_model = settings.OLLAMA_MODEL_DEFAULT
            temperature = 0.7
        else:  # professional
            default_model = settings.OLLAMA_MODEL_DEFAULT
            temperature = 0.5

        # Use model_override if provided, otherwise use tone-based selection
        model = model_override if model_override else default_model

        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": self.keep_alive,  # Auto-unload after inactivity (default: 30s)
            "options": {
                "temperature": temperature,
                "num_predict": settings.OLLAMA_MAX_TOKENS,
            }
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            logger.info(f"Text generated using {model} (auto-unload in {self.keep_alive})")
            return data.get("response", "").strip()

    async def health_check(self) -> bool:
        """Check if Ollama is running"""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False

