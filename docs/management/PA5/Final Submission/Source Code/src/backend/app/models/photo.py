"""
Photo ORM model representing finalized composite photo strips.
"""

import uuid
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import CHAR, String, Text, Boolean, CheckConstraint, ForeignKey, Index, desc, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import conv
from app.models.base import Base, TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.event import Event
    from app.models.guest_session import GuestSession
    from app.models.photo_reaction import PhotoReaction
    from app.models.moderation import Report


class Photo(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "photos"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    guest_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("guest_sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    public_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )
    uploader_name: Mapped[str] = mapped_column(
        String(60),
        nullable=False
    )
    image_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    thumbnail_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    layout_type: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint("layout_type IN ('1x4', '2x2', 'polaroid', 'single')", name="check_photo_layout"),
        default="1x4",
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False
    )
    content_sha256: Mapped[Optional[str]] = mapped_column(
        CHAR(64),
        nullable=True,
    )
    status_before_hidden: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )
    is_favorite: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    canvas_metadata: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )

    # Relationships
    event: Mapped["Event"] = relationship(
        "Event",
        back_populates="photos"
    )
    guest_session: Mapped[Optional["GuestSession"]] = relationship(
        "GuestSession",
        back_populates="photos"
    )
    reactions: Mapped[List["PhotoReaction"]] = relationship(
        "PhotoReaction",
        back_populates="photo",
        cascade="all, delete-orphan"
    )
    reports: Mapped[List["Report"]] = relationship(
        "Report",
        back_populates="photo",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "layout_type IN ('1x4', '2x2', 'polaroid', 'single')",
            name=conv("check_photo_layout"),
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'hidden')",
            name=conv("check_photo_status"),
        ),
        CheckConstraint(
            "(status = 'hidden' AND status_before_hidden IN ('pending', 'approved', 'rejected')) "
            "OR (status <> 'hidden' AND status_before_hidden IS NULL)",
            name="check_photo_hidden_state",
        ),
        Index("idx_photos_event_status_created", "event_id", "status", desc("created_at")),
        Index(
            "uq_photos_event_guest_content_sha256",
            "event_id",
            "guest_session_id",
            "content_sha256",
            unique=True,
            postgresql_where=text("guest_session_id IS NOT NULL AND content_sha256 IS NOT NULL"),
            sqlite_where=text("guest_session_id IS NOT NULL AND content_sha256 IS NOT NULL"),
        ),
        Index(
            "idx_photos_album_page",
            "event_id",
            desc("created_at"),
            desc("id"),
            postgresql_where=text("deleted_at IS NULL"),
            sqlite_where=text("deleted_at IS NULL"),
        ),
    )
