"""
Asset ORM model representing graphic resources (stickers, frames, backgrounds) and AI metadata tags.
"""

import uuid
from datetime import datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Text, Boolean, DateTime, CheckConstraint, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    public_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    type: Mapped[str] = mapped_column(
        String(30),
        CheckConstraint("type IN ('sticker', 'frame', 'filter', 'background')", name="check_asset_type"),
        nullable=False,
        index=True
    )
    file_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    preview_url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    tags: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        server_default=text("'{}'::jsonb"),
        nullable=False
    )
    is_system: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    creator: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="uploaded_assets"
    )

    __table_args__ = (
        Index("idx_assets_type_active", "type", "is_active"),
        Index("idx_assets_tags_gin", "tags", postgresql_using="gin"),
    )
