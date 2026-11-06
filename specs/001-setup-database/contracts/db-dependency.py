"""
SnapBooth Database Contracts
Feature: 001-setup-database

This file defines the public interface contracts for:
1. The FastAPI asynchronous database session dependency (`get_db`).
2. The Database Health Check route response schema.
"""

from typing import AsyncGenerator, Protocol
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession


# -----------------------------------------------------------------------------
# 1. Dependency Contract: get_db
# -----------------------------------------------------------------------------

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI Dependency that yields an AsyncSession per request.
    
    Guarantees:
    - Yields a non-blocking AsyncSession backed by the asyncpg connection pool.
    - Automatically rolls back any uncommitted transaction on exception.
    - Closes session and safely returns connection to the pool in a finally block.
    
    Usage in FastAPI routes:
        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(Item))
            return result.scalars().all()
    """
    raise NotImplementedError("Interface contract stub - to be implemented in app/core/database.py")


# -----------------------------------------------------------------------------
# 2. Database Health Check Contract: /api/v1/health/db
# -----------------------------------------------------------------------------

class DatabaseHealthDetails(BaseModel):
    """Details returned during database connectivity health probe."""
    database_version: str = Field(
        ...,
        description="PostgreSQL server version string",
        example="PostgreSQL 16.3 on x86_64-pc-linux-musl"
    )
    latency_ms: float = Field(
        ...,
        description="Round-trip query latency in milliseconds for executing `SELECT 1`",
        example=4.25
    )
    pool_size: int = Field(
        ...,
        description="Configured steady-state pool size",
        example=10
    )
    checked_at: str = Field(
        ...,
        description="ISO 8601 timestamp of health probe execution",
        example="2026-11-06T12:00:00Z"
    )


class DatabaseHealthResponse(BaseModel):
    """Uniform API response schema for database health endpoint."""
    success: bool = Field(True, description="Indicates if probe succeeded")
    data: DatabaseHealthDetails = Field(..., description="Telemetry details")
    message: str = Field("Database connection is healthy", description="Human-readable status")
