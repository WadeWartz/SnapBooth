"""
PhotoReaction ORM model representing emoji reactions on event photos.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, DateTime, CheckConstraint, ForeignKey, Index, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

if TYPE_CHECKING:
    from app.models.photo import Photo
    from app.models.guest_session import GuestSession


class PhotoReaction(Base):
    __tablename__ = "photo_reactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )
    photo_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("photos.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    guest_session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("guest_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    reaction_type: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint("reaction_type IN ('heart', 'fire', 'cheer')", name="check_reaction_type"),
        default="heart",
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    photo: Mapped["Photo"] = relationship(
        "Photo",
        back_populates="reactions"
    )
    guest_session: Mapped["GuestSession"] = relationship(
        "GuestSession",
        back_populates="reactions"
    )

    __table_args__ = (
        Index("idx_reactions_photo", "photo_id"),
    )
