"""
Base declarative class and reusable mixins for SQLAlchemy 2.0 models.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy 2.0 declarative models in SnapBooth.
    """
    pass


class TimestampMixin:
    """
    Mixin providing standard audit timestamps for creation and modification.
    """
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )


class SoftDeleteMixin:
    """
    Mixin providing hybrid soft delete support with a nullable timestamp.
    """
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        index=True
    )

    @property
    def is_deleted(self) -> bool:
        """Returns True if the record has been soft-deleted."""
        return self.deleted_at is not None
