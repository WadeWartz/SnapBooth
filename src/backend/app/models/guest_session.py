"""
GuestSession ORM model representing frictionless guest attendee sessions.
"""

import uuid
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, DateTime, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

if TYPE_CHECKING:
    from app.models.event import Event
    from app.models.photo import Photo
    from app.models.photo_reaction import PhotoReaction


class GuestSession(Base):
    __tablename__ = "guest_sessions"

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
    display_name: Mapped[str] = mapped_column(
        String(60),
        default="Khách tham gia",
        nullable=False
    )
    device_fingerprint: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    token_hash: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        nullable=False
    )
    last_active_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Relationships
    event: Mapped["Event"] = relationship(
        "Event",
        back_populates="guest_sessions"
    )
    photos: Mapped[List["Photo"]] = relationship(
        "Photo",
        back_populates="guest_session"
    )
    reactions: Mapped[List["PhotoReaction"]] = relationship(
        "PhotoReaction",
        back_populates="guest_session",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_guest_sessions_event", "event_id"),
    )
