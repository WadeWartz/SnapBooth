from typing import Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App Config
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "SnapBooth API"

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

    # Security & Authentication
    SECRET_KEY: str = "dev-secret-key-change-in-production-snapbooth-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # Cloud Media Storage (Cloudinary)
    CLOUDINARY_CLOUD_NAME: Optional[str] = None
    CLOUDINARY_API_KEY: Optional[str] = None
    CLOUDINARY_API_SECRET: Optional[str] = None

    # AI Concept Advisor (Groq)
    GROQ_API_KEY: Optional[str] = None

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_async_db_url(cls, v: Optional[str]) -> str:
        """
        Ensures the database URL always uses the asynchronous `postgresql+asyncpg://` driver prefix.
        Automatically normalizes `postgresql://` and `postgres://` from cloud connection strings.
        """
        if not v:
            return "postgresql+asyncpg://snapbooth_user:snapbooth_secret@localhost:5432/snapbooth_dev"
        if v.startswith("postgres://"):
            return v.replace("postgres://", "postgresql+asyncpg://", 1)
        if v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
