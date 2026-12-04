"""Transactional producers and resilient post-commit work dispatch."""

import asyncio
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.services import cloudinary_service

NOTIFICATION_TYPES = {
    "new_photo_approved",
    "photo_removed",
    "event_unavailable",
}
POLL_INTERVAL_SECONDS = 0.25
LEASE_SECONDS = 30
RETRY_BASE_SECONDS = 1
RETRY_MAX_SECONDS = 300

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OutboxMessage:
    id: uuid.UUID
    event_id: uuid.UUID
    photo_id: Optional[uuid.UUID]
    work_type: str
    payload: dict
    attempt_count: int


def enqueue_notification(
    db: AsyncSession,
    *,
    event_id: uuid.UUID,
    work_type: str,
    photo_id: Optional[uuid.UUID] = None,
    payload: Optional[dict] = None,
) -> PhotoEventOutbox:
    """Add a notification row to the caller's existing transaction."""
    if work_type not in NOTIFICATION_TYPES:
        raise ValueError(f"Unsupported notification type: {work_type}")
    row = PhotoEventOutbox(
        event_id=event_id,
        photo_id=photo_id,
        work_type=work_type,
        payload=payload or {},
    )
    db.add(row)
    return row


def enqueue_photo_status_notification(
    db: AsyncSession,
    *,
    photo: Photo,
    previous_status: Optional[str],
    new_status: str,
) -> Optional[PhotoEventOutbox]:
    """Expose the same-transaction notification hook needed by moderation."""
    if new_status == "approved" and photo.deleted_at is None:
        return enqueue_notification(
            db,
            event_id=photo.event_id,
            photo_id=photo.id,
            work_type="new_photo_approved",
            payload={"photo_id": str(photo.id)},
        )
    if previous_status == "approved" and new_status != "approved":
        return enqueue_notification(
            db,
            event_id=photo.event_id,
            photo_id=photo.id,
            work_type="photo_removed",
            payload={"photo_id": str(photo.id)},
        )
    return None


def enqueue_event_unavailable(
    db: AsyncSession,
    *,
    event_id: uuid.UUID,
) -> PhotoEventOutbox:
    return enqueue_notification(
        db,
        event_id=event_id,
        work_type="event_unavailable",
        payload={"event_id": str(event_id)},
    )


def enqueue_cloudinary_cleanup(
    db: AsyncSession,
    *,
    photo: Photo,
) -> PhotoEventOutbox:
    row = PhotoEventOutbox(
        event_id=photo.event_id,
        photo_id=photo.id,
        work_type="delete_cloudinary_media",
        payload={"public_id": photo.public_id},
    )
    db.add(row)
    return row


async def _claim_next(
    session_factory: async_sessionmaker[AsyncSession],
) -> Optional[OutboxMessage]:
    now = datetime.now(timezone.utc)
    async with session_factory() as db:
        result = await db.execute(
            select(PhotoEventOutbox)
            .where(
                PhotoEventOutbox.delivered_at.is_(None),
                PhotoEventOutbox.available_at <= now,
                or_(
                    PhotoEventOutbox.lease_until.is_(None),
                    PhotoEventOutbox.lease_until <= now,
                ),
            )
            .order_by(PhotoEventOutbox.created_at, PhotoEventOutbox.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        row = result.scalar_one_or_none()
        if row is None:
            await db.rollback()
            return None
        row.lease_until = now + timedelta(seconds=LEASE_SECONDS)
        message = OutboxMessage(
            id=row.id,
            event_id=row.event_id,
            photo_id=row.photo_id,
            work_type=row.work_type,
            payload=dict(row.payload or {}),
            attempt_count=row.attempt_count,
        )
        await db.commit()
        return message


async def _dispatch_notification(
    message: OutboxMessage,
    session_factory: async_sessionmaker[AsyncSession],
    socket_server,
) -> None:
    room = f"event:{message.event_id}"
    if message.work_type == "new_photo_approved":
        if message.photo_id is None:
            raise ValueError("Approved-photo notification is missing photo_id.")
        async with session_factory() as db:
            result = await db.execute(
                select(Photo).where(
                    Photo.id == message.photo_id,
                    Photo.event_id == message.event_id,
                    Photo.status == "approved",
                    Photo.deleted_at.is_(None),
                )
            )
            photo = result.scalar_one_or_none()
            if photo is None:
                return
            payload = {
                "notification_id": str(message.id),
                "event_id": str(message.event_id),
                "photo": {
                    "id": str(photo.id),
                    "image_url": photo.image_url,
                    "thumbnail_url": photo.thumbnail_url,
                    "layout_type": photo.layout_type,
                    "created_at": photo.created_at.isoformat(),
                },
            }
        await socket_server.emit(
            "new_photo_approved",
            payload,
            room=room,
        )
        return

    if message.work_type == "photo_removed":
        photo_id = message.photo_id or message.payload.get("photo_id")
        if not photo_id:
            raise ValueError("Photo-removal notification is missing photo_id.")
        await socket_server.emit(
            "photo_removed",
            {
                "notification_id": str(message.id),
                "event_id": str(message.event_id),
                "photo_id": str(photo_id),
            },
            room=room,
        )
        return

    if message.work_type == "event_unavailable":
        await socket_server.emit(
            "event_unavailable",
            {
                "notification_id": str(message.id),
                "event_id": str(message.event_id),
            },
            room=room,
        )
        await socket_server.close_room(room, namespace="/")
        return

    raise ValueError(f"Unsupported outbox notification type: {message.work_type}")


async def _perform_work(
    message: OutboxMessage,
    session_factory: async_sessionmaker[AsyncSession],
    socket_server,
) -> None:
    if message.work_type == "delete_cloudinary_media":
        public_id = message.payload.get("public_id")
        if not public_id:
            raise ValueError("Cloudinary cleanup work is missing public_id.")
        result = await cloudinary_service.delete_asset_image(public_id)
        if result.get("result") not in {"ok", "not found"}:
            raise RuntimeError("Cloudinary did not confirm image deletion.")
        return

    if message.work_type not in NOTIFICATION_TYPES:
        raise ValueError("Unsupported outbox work type.")
    await _dispatch_notification(message, session_factory, socket_server)


async def process_outbox_once(
    session_factory: async_sessionmaker[AsyncSession],
    socket_server,
) -> bool:
    """Claim and process one row; return whether work was attempted."""
    message = await _claim_next(session_factory)
    if message is None:
        return False
    try:
        await _perform_work(message, session_factory, socket_server)
        async with session_factory() as db:
            row = await db.get(PhotoEventOutbox, message.id)
            if row is not None and row.delivered_at is None:
                row.delivered_at = datetime.now(timezone.utc)
                row.lease_until = None
                row.last_error = None
                await db.commit()
    except Exception as exc:
        retry_number = message.attempt_count + 1
        delay = min(
            RETRY_BASE_SECONDS * (2 ** min(retry_number - 1, 30)),
            RETRY_MAX_SECONDS,
        )
        async with session_factory() as db:
            row = await db.get(PhotoEventOutbox, message.id)
            if row is not None and row.delivered_at is None:
                row.attempt_count = retry_number
                row.available_at = datetime.now(timezone.utc) + timedelta(seconds=delay)
                row.lease_until = None
                row.last_error = type(exc).__name__
                await db.commit()
        logger.warning(
            "Photo outbox work failed and was scheduled for retry.",
            extra={
                "outbox_id": str(message.id),
                "work_type": message.work_type,
                "attempt_count": retry_number,
                "error_type": type(exc).__name__,
            },
        )
    return True


async def run_outbox_worker(
    session_factory: async_sessionmaker[AsyncSession],
    socket_server,
) -> None:
    """Poll durable work sequentially so Event notifications preserve row order."""
    while True:
        try:
            attempted = await process_outbox_once(session_factory, socket_server)
            if not attempted:
                await asyncio.sleep(POLL_INTERVAL_SECONDS)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Photo outbox worker iteration failed.")
            await asyncio.sleep(POLL_INTERVAL_SECONDS)
