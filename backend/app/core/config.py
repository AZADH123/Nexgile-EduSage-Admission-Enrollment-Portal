"""Environment-driven application configuration for development, testing, and production.

Supports PostgreSQL 16+ (Psycopg 3) + pgvector in Docker/RDS, SQLite fallback for
lightweight local tests, Redis caching, Amazon S3 document storage, AWS Bedrock AI,
and AWS Secrets Manager integration — with zero hardcoded credentials.
"""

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
    app_env: str = "development"  # development | testing | production
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    version: str = "2.0.0"

    # Security & JWT
    secret_key: str = "dev-only-nexgile-edusage-secret-key-change-in-production-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    password_reset_expire_minutes: int = 30

    # Database (PostgreSQL 16+ via psycopg 3 for dev/prod; SQLite supported for unit tests)
    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'nexgile_edusage.db').as_posix()}"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800
    db_ssl_mode: str = ""  # e.g. require | verify-full for Amazon RDS
    pgvector_enabled: bool = True
    pgvector_embedding_dim: int = 1024  # Amazon Titan Text Embeddings v2 default

    # Redis Cache (ElastiCache Redis in production / Docker Redis locally)
    redis_url: str = ""
    redis_enabled: bool = False

    # Document Storage (local | s3)
    storage_provider: str = "local"
    upload_dir: str = str(BASE_DIR / "uploads")
    max_upload_size_mb: int = 10
    allowed_upload_extensions: str = ".pdf,.png,.jpg,.jpeg,.doc,.docx,.txt"

    # Amazon S3 (IAM Role / EKS Pod Identity — never static keys in code)
    aws_region: str = "us-east-1"
    s3_bucket_name: str = ""
    s3_kms_key_id: str = ""
    s3_presign_expiration_seconds: int = 900

    # AWS Secrets Manager (optional runtime secret hydration in EKS)
    aws_secrets_manager_enabled: bool = False
    aws_secret_name: str = ""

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

    # AI / RAG / AWS Bedrock
    ai_provider: str = "fallback"  # fallback | bedrock | openai | gemini
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20240620-v1:0"
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"
    bedrock_timeout_seconds: int = 30
    bedrock_max_retries: int = 3
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    embedding_provider: str = "tfidf"  # tfidf | bedrock | bge
    bge_model_name: str = "BAAI/bge-small-en-v1.5"
    rag_top_k: int = 4
    rag_escalation_threshold: float = 0.20

    # Observability
    prometheus_enabled: bool = True
    log_format: str = "text"  # text | json

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize relative sqlite paths and ensure postgresql uses psycopg 3 driver."""
        if not isinstance(value, str):
            return value
        if value.startswith("sqlite:///./"):
            rel = value.replace("sqlite:///./", "", 1)
            return f"sqlite:///{(BASE_DIR / rel).as_posix()}"
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://") and "+psycopg" not in value:
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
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

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()


settings = get_settings()
