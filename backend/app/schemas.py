"""
API Schemas
============
Request/Response contracts.
This API is STABLE - do not change even when UI is added.
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """
    Request to generate content.

    Frontend sends:
    - platform (linkedin/instagram/twitter)
    - topic (what to write about)
    - tone (professional/casual/creative/analytical)
    - model (optional - override automatic model selection)
    - include_image (optional)

    Model selection:
    - If `model` is provided, it overrides the tone-based selection
    - If `model` is not provided, backend auto-selects based on tone
    """
    platform: Literal["linkedin", "instagram", "twitter"] = Field(
        ...,
        description="Target social media platform"
    )
    topic: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="What to write about"
    )
    tone: Literal["professional", "casual", "creative", "analytical"] = Field(
        default="professional",
        description="Writing tone/style - affects temperature and default model selection"
    )
    model: Optional[str] = Field(
        default=None,
        description="Override model selection (e.g., 'mistral:7b', 'llama3:8b', 'qwen2.5:7b'). If not provided, auto-selects based on tone."
    )
    include_image: bool = Field(
        default=False,
        description="Whether to generate an accompanying image"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "platform": "linkedin",
                    "topic": "I built a tool to write daily",
                    "tone": "professional",
                    "include_image": True
                },
                {
                    "platform": "twitter",
                    "topic": "AI trends in 2024",
                    "tone": "creative",
                    "model": "qwen2.5:7b",
                    "include_image": False
                }
            ]
        }
    }


class GenerateResponse(BaseModel):
    """
    Response from content generation.

    Returns:
    - caption (the generated text)
    - image_path (path to generated image, if requested)
    - platform (confirms which platform)
    """
    caption: str = Field(..., description="Generated caption/text")
    image_path: Optional[str] = Field(
        default=None,
        description="Path to generated image (if include_image was True)"
    )
    platform: str = Field(..., description="Target platform")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    ollama: bool
    stable_diffusion: bool

