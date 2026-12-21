from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


# Resolve .env from repo root (d:\smart-ai-lms\.env) or local backend/.env (e.g., Docker)
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_ROOT_ENV = _BACKEND_DIR.parent / ".env"
_LOCAL_ENV = _BACKEND_DIR / ".env"
_ENV_FILE = _ROOT_ENV if _ROOT_ENV.exists() else _LOCAL_ENV


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "Smart AI LMS"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

    # Security
    SECRET_KEY: str = "dev-secret-key-replace-before-production-deployment-2026"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ALGORITHM: str = "HS256"

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "smart_ai_lms"
    # "auto": use real MongoDB when reachable, fall back to in-memory store for dev
    # "true": always use in-memory store | "false": require real MongoDB
    USE_MOCK_DB: str = "auto"

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_TEMPERATURE: float = 0.4

    # Uploads & RAG
    UPLOAD_DIR: str = "../uploads"
    MAX_UPLOAD_SIZE_MB: int = 20
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 200
    RAG_TOP_K: int = 4

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Seed sample data on startup if DB is empty
    SEED_SAMPLE_DATA: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def resolved_upload_dir(self) -> Path:
        upload_path = Path(self.UPLOAD_DIR)
        if not upload_path.is_absolute():
            upload_path = (_BACKEND_DIR / upload_path).resolve()
        upload_path.mkdir(parents=True, exist_ok=True)
        return upload_path

    @property
    def openai_configured(self) -> bool:
        key = (self.OPENAI_API_KEY or "").strip()
        return bool(key) and not key.startswith("your_openai_api_key")


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
