"""
Database session re-export for compatibility.
"""

from app.core.database import (
    async_engine as engine,
    AsyncSessionLocal,
    get_db,
)

__all__ = ["engine", "AsyncSessionLocal", "get_db"]
