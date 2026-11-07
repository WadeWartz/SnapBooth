"""
User ORM model representing Host and Admin accounts.
"""

import uuid
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Text, Boolean, CheckConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.event import Event
    from app.models.asset import Asset


class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    role: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint("role IN ('admin', 'host')", name="check_user_role"),
        default="host",
        nullable=False
    )
    avatar_url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # Relationships
    events: Mapped[List["Event"]] = relationship(
        "Event",
        back_populates="host",
        cascade="all, delete-orphan"
    )
    uploaded_assets: Mapped[List["Asset"]] = relationship(
        "Asset",
        back_populates="creator"
    )
