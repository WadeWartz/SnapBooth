"""
Declarative base re-export for database models.
"""

from app.models.base import Base, NAMING_CONVENTION

__all__ = ["Base", "NAMING_CONVENTION"]
