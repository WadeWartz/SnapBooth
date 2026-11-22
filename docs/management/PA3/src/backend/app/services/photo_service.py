"""
Photo service providing business logic and database persistence for camera captures.
"""

import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.photo import Photo
from app.schemas.photo import PhotoCreateRequest, PhotoRead


async def create_photo(
    db: AsyncSession,
    payload: PhotoCreateRequest,
) -> PhotoRead:
    """
    Persist a newly captured photo to the database.
    Resolves target event by UUID or alphanumeric event code.
    """
    target_event: Optional[Event] = None

    if payload.event_id:
        result = await db.execute(
            select(Event).where(Event.id == payload.event_id, Event.deleted_at.is_(None))
        )
        target_event = result.scalar_one_or_none()
    elif payload.event_code:
        normalized_code = payload.event_code.strip().upper()
        result = await db.execute(
            select(Event).where(Event.event_code == normalized_code, Event.deleted_at.is_(None))
        )
        target_event = result.scalar_one_or_none()

    # Fallback to the first active event (e.g. DEMO2026) if none matched
    if not target_event:
        result = await db.execute(
            select(Event).where(Event.deleted_at.is_(None)).order_by(Event.created_at.desc()).limit(1)
        )
        target_event = result.scalar_one_or_none()

    if not target_event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active event not found. Please verify the event code.",
        )

    public_id = f"photo_{uuid.uuid4().hex[:12]}"
    image_url = payload.image_data
    thumbnail_url = payload.thumbnail_data if payload.thumbnail_data else payload.image_data

    new_photo = Photo(
        event_id=target_event.id,
        guest_session_id=payload.guest_session_id,
        public_id=public_id,
        uploader_name=payload.uploader_name.strip(),
        image_url=image_url,
        thumbnail_url=thumbnail_url,
        layout_type=payload.layout_type,
        status="approved",
        is_favorite=False,
    )

    db.add(new_photo)
    await db.flush()
    await db.refresh(new_photo)

    return PhotoRead.model_validate(new_photo)


async def get_event_photos(
    db: AsyncSession,
    event_identifier: str,
) -> List[PhotoRead]:
    """
    Retrieve all non-deleted photos for an event, ordered by newest first.
    Accepts either an Event UUID or an alphanumeric event code (e.g. 'DEMO2026').
    """
    target_event_id: Optional[uuid.UUID] = None

    # Check if identifier is a valid UUID
    try:
        target_event_id = uuid.UUID(event_identifier)
    except ValueError:
        pass

    if not target_event_id:
        normalized_code = event_identifier.strip().upper()
        res = await db.execute(
            select(Event.id).where(Event.event_code == normalized_code, Event.deleted_at.is_(None))
        )
        target_event_id = res.scalar_one_or_none()

    if not target_event_id:
        return []

    stmt = (
        select(Photo)
        .where(Photo.event_id == target_event_id, Photo.deleted_at.is_(None))
        .order_by(desc(Photo.created_at))
    )
    result = await db.execute(stmt)
    photos = result.scalars().all()

    return [PhotoRead.model_validate(p) for p in photos]
