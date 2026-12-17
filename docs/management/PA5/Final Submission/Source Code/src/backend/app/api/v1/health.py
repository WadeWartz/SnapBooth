import time
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db

router = APIRouter()


class DatabaseHealthDetails(BaseModel):
    """Details returned during database connectivity health probe."""
    database_version: str = Field(
        ...,
        description="PostgreSQL server version string",
        examples=["PostgreSQL 16.3 on x86_64-pc-linux-musl"]
    )
    latency_ms: float = Field(
        ...,
        description="Round-trip query latency in milliseconds for executing probe",
        examples=[4.25]
    )
    pool_size: int = Field(
        ...,
        description="Configured steady-state pool size",
        examples=[10]
    )
    checked_at: str = Field(
        ...,
        description="ISO 8601 timestamp of health probe execution",
        examples=["2026-11-06T12:00:00Z"]
    )


class DatabaseHealthResponse(BaseModel):
    """Uniform API response schema for database health endpoint."""
    success: bool = Field(True, description="Indicates if probe succeeded")
    data: DatabaseHealthDetails = Field(..., description="Telemetry details")
    message: str = Field("Database connection is healthy", description="Human-readable status")


@router.get(
    "/db",
    response_model=DatabaseHealthResponse,
    summary="Database Connectivity Health Check",
    description="Probes the PostgreSQL database, executes SELECT version(), and returns latency and pool information."
)
async def check_database_health(db: AsyncSession = Depends(get_db)) -> DatabaseHealthResponse:
    start_time = time.perf_counter()
    try:
        result = await db.execute(text("SELECT version();"))
        db_version = result.scalar() or "Unknown"
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return DatabaseHealthResponse(
            success=True,
            data=DatabaseHealthDetails(
                database_version=db_version,
                latency_ms=latency_ms,
                pool_size=settings.DB_POOL_SIZE,
                checked_at=datetime.now(timezone.utc).isoformat()
            ),
            message="Database connection is healthy"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connectivity check failed: {str(e)}"
        )


@router.get(
    "/",
    summary="General API Health Check",
    description="Basic service liveness probe."
)
async def service_health():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
