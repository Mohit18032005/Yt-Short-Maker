import os
from pydantic_settings import BaseSettings
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
TEMP_DIR = BASE_DIR / "temp_storage"

# Ensure temp directory exists
TEMP_DIR.mkdir(parents=True, exist_ok=True)

class Settings(BaseSettings):
    PROJECT_NAME: str = "Shorts Generator API"
    API_V1_STR: str = "/api"
    
    # AI API Keys
    OPENAI_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None
    
    # Local Storage Settings
    TEMP_STORAGE_DIR: str = str(TEMP_DIR)
    
    # Server configuration
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
