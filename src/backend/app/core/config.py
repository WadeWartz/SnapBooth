from pathlib import Path
from typing import List, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # App Config
    APP_ENV: str = "development"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "SnapBooth API"
    APP_NAME: str = "SnapBooth API"

    # Database Configuration
    DATABASE_URL: str = (
        "postgresql+asyncpg://snapbooth_user:snapbooth_secret@localhost:5432/snapbooth_dev"
    )

    # Connection Pooling Parameters
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    # Set to 0 to disable prepared statement caching for PgBouncer/Neon/Supabase compatibility
    DB_PREPARED_STATEMENT_CACHE_SIZE: int = 0
    DB_ECHO: bool = False

    # Security & Authentication (SB-62)
    SECRET_KEY: str = "snapbooth-dev-secret-key-change-in-production-min-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REMEMBER_ME_EXPIRE_DAYS: int = 30
    GUEST_TOKEN_EXPIRE_HOURS: int = 24
    PASSWORD_RESET_EXPIRE_MINUTES: int = 15

    GOOGLE_CLIENT_ID: str = "your-google-client-id.apps.googleusercontent.com"
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Outbound Email (Brevo HTTP API / Gmail SMTP)
    BREVO_API_KEY: Optional[str] = None
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: Optional[str] = None
    SMTP_FROM_NAME: str = "SnapBooth"

    # Cloud Media Storage (Cloudinary)
    CLOUDINARY_CLOUD_NAME: Optional[str] = None
    CLOUDINARY_API_KEY: Optional[str] = None
    CLOUDINARY_API_SECRET: Optional[str] = None

    # Feature 009 limits remain unset until deployment benchmarks are approved.
    DOWNLOAD_MAX_QUEUED_OPERATIONS: Optional[int] = None
    DOWNLOAD_MAX_PREPARING_OPERATIONS: Optional[int] = None
    DOWNLOAD_MAX_READY_ARCHIVES: Optional[int] = None
    DOWNLOAD_MAX_ACTIVE_TRANSFERS: Optional[int] = None
    DOWNLOAD_MAX_MEDIA_TRANSFERS: Optional[int] = None
    DOWNLOAD_MAX_SOURCE_BYTES: Optional[int] = None
    DOWNLOAD_MAX_ARCHIVE_BYTES: Optional[int] = None
    DOWNLOAD_MAX_AGGREGATE_BYTES: Optional[int] = None
    DOWNLOAD_ZIP_WORKERS: Optional[int] = None
    DOWNLOAD_CONNECT_TIMEOUT_SECONDS: Optional[float] = None
    DOWNLOAD_READ_TIMEOUT_SECONDS: Optional[float] = None
    DOWNLOAD_POOL_TIMEOUT_SECONDS: Optional[float] = None
    DOWNLOAD_OPERATION_TIMEOUT_SECONDS: Optional[float] = None
    DOWNLOAD_MAX_RETRIES: Optional[int] = None
    DOWNLOAD_RETRY_BACKOFF_SECONDS: Optional[float] = None
    DOWNLOAD_IDLE_EXPIRY_SECONDS: Optional[float] = None
    DOWNLOAD_RESPONSE_CHUNK_BYTES: Optional[int] = None

    # AI Concept Advisor (Groq)
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_TIMEOUT_SECONDS: float = 8.0
    GROQ_API_BASE_URL: str = "https://api.groq.com/openai/v1"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_async_db_url(cls, v: Optional[str]) -> str:
        """
        Ensures the database URL always uses the asynchronous `postgresql+asyncpg://` driver prefix.
        Automatically normalizes `postgresql://` and `postgres://` from cloud connection strings,
        while leaving SQLite alone.
        """
        if not v:
            return "postgresql+asyncpg://snapbooth_user:snapbooth_secret@localhost:5432/snapbooth_dev"
        if v.startswith("postgres://"):
            v = v.replace("postgres://", "postgresql+asyncpg://", 1)
        elif v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
            v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
        if v.startswith("postgresql+asyncpg://") and "?" in v:
            parts = urlsplit(v)
            params = []
            has_ssl = False
            for key, val in parse_qsl(parts.query, keep_blank_values=True):
                lower = key.lower()
                if lower == "channel_binding":
                    continue
                if lower == "sslmode":
                    if not has_ssl:
                        params.append(("ssl", val))
                        has_ssl = True
                    continue
                if lower == "ssl":
                    has_ssl = True
                params.append((key, val))
            v = urlunsplit(parts._replace(query=urlencode(params)))
        return v

    model_config = SettingsConfigDict(
        env_file=BACKEND_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
