"""
Event ORM model representing photobooth events created by Hosts.
"""

import uuid
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Boolean, Integer, DateTime, CheckConstraint, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.guest_session import GuestSession
    from app.models.photo import Photo


class Event(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )
    host_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    title: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    event_code: Mapped[str] = mapped_column(
        String(8),
        unique=True,
        nullable=False,
        index=True
    )
    qr_code_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint("status IN ('draft', 'active', 'locked', 'archived')", name="check_event_status"),
        default="draft",
        nullable=False
    )
    is_moderated: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    countdown_sec: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("countdown_sec IN (3, 5, 10)", name="check_event_countdown"),
        default=5,
        nullable=False
    )
    allowed_layouts: Mapped[list] = mapped_column(
        JSONB,
        default=lambda: ["1x4", "2x2"],
        server_default=text("'[\"1x4\", \"2x2\"]'::jsonb"),
        nullable=False
    )
    start_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    end_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    host: Mapped["User"] = relationship(
        "User",
        back_populates="events",
        foreign_keys=[host_id],
        primaryjoin="Event.host_id == User.id"
    )
    guest_sessions: Mapped[List["GuestSession"]] = relationship(
        "GuestSession",
        back_populates="event",
        cascade="all, delete-orphan"
    )
    photos: Mapped[List["Photo"]] = relationship(
        "Photo",
        back_populates="event",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_events_status_deleted", "status", "deleted_at"),
    )
