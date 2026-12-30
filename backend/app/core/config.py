"""Environment-driven application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Centralized application settings loaded from environment or .env file."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Nexgile-EduSage Admission & Enrollment Portal"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    version: str = "1.0.0"

    # Security & JWT
    secret_key: str = "dev-only-nexgile-edusage-secret-key-change-in-production-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    password_reset_expire_minutes: int = 30

    # Database (modular: swap SQLite URL for PostgreSQL without code changes)
    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'nexgile_edusage.db').as_posix()}"

    # Persistent file storage
    upload_dir: str = str(BASE_DIR / "uploads")
    max_upload_size_mb: int = 10
    allowed_upload_extensions: str = ".pdf,.png,.jpg,.jpeg,.doc,.docx,.txt"

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://localhost:80"

    # External Providers (all interchangeable & safe in basic/offline mode)
    email_provider: str = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "admissions@nexgile-edusage.edu"
    sms_provider: str = "console"
    ocr_provider: str = "mock"

    # AI / RAG / Embeddings
    ai_provider: str = "fallback"  # fallback | openai | gemini
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    embedding_provider: str = "tfidf"  # tfidf | bge
    bge_model_name: str = "BAAI/bge-small-en-v1.5"
    rag_top_k: int = 4
    rag_escalation_threshold: float = 0.20

    @field_validator("database_url", mode="before")
    @classmethod
    def resolve_sqlite_path(cls, value: str) -> str:
        """Normalize relative sqlite:///./path URLs relative to backend directory."""
        if isinstance(value, str) and value.startswith("sqlite:///./"):
            rel = value.replace("sqlite:///./", "", 1)
            return f"sqlite:///{(BASE_DIR / rel).as_posix()}"
        return value

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {
            ext.strip().lower() if ext.strip().startswith(".") else f".{ext.strip().lower()}"
            for ext in self.allowed_upload_extensions.split(",")
            if ext.strip()
        }

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()


settings = get_settings()
