"""
SQLAlchemy 2.0 Declarative Models Package.
Exports all models so that Base.metadata can discover them for Alembic migrations.
"""

from app.models.base import Base, TimestampMixin, SoftDeleteMixin
from app.models.user import User
from app.models.password_reset import PasswordResetToken
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.models.asset import Asset
from app.models.photo_reaction import PhotoReaction
from app.models.moderation import Report, AuditLog
from app.models.photo_submission_key import PhotoSubmissionKey
from app.models.photo_event_outbox import PhotoEventOutbox

__all__ = [
    "Base",
    "TimestampMixin",
    "SoftDeleteMixin",
    "User",
    "PasswordResetToken",
    "Event",
    "GuestSession",
    "Photo",
    "Asset",
    "PhotoReaction",
    "Report",
    "AuditLog",
    "PhotoSubmissionKey",
    "PhotoEventOutbox",
]
