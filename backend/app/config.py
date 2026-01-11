"""
Configuration
==============
Centralized config for AI infrastructure.
All settings are loaded from the root .env file.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Find the root .env file (one level up from backend)
ROOT_DIR = Path(__file__).parent.parent.parent
ENV_FILE = ROOT_DIR / ".env"


class Settings(BaseSettings):
    """Application settings - loaded from root .env file."""

    # ===================
    # Service Ports (from .env)
    # ===================
    PORT_BACKEND: int = 5221
    PORT_OLLAMA: int = 5222
    PORT_SD_WEBUI: int = 5223
    PORT_FRONTEND: int = 5224

    # ===================
    # Ollama (Text Generation)
    # ===================
    OLLAMA_MODEL_DEFAULT: str = "mistral:7b"
    OLLAMA_MODEL_CREATIVE: str = "llama3:8b"
    OLLAMA_MODEL_ANALYTICAL: str = "qwen2.5:7b"
    OLLAMA_MAX_TOKENS: int = 300
    OLLAMA_TIMEOUT: int = 60
    OLLAMA_KEEP_ALIVE: str = "30s"

    # ===================
    # Stable Diffusion
    # ===================
    SD_MAX_WIDTH: int = 768
    SD_MAX_HEIGHT: int = 768
    SD_STEPS: int = 25
    SD_TIMEOUT: int = 180

    # ===================
    # Server Configuration
    # ===================
    HOST: str = "0.0.0.0"
    DEBUG: bool = True

    # ===================
    # Output Configuration
    # ===================
    OUTPUT_DIR: str = "outputs"

    # Computed properties
    @property
    def PORT(self) -> int:
        return self.PORT_BACKEND

    @property
    def OLLAMA_URL(self) -> str:
        return f"http://localhost:{self.PORT_OLLAMA}"

    @property
    def SD_URL(self) -> str:
        return f"http://localhost:{self.PORT_SD_WEBUI}"

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"


settings = Settings()
