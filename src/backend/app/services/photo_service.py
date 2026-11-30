"""
Photo service providing business logic and database persistence for camera captures.
"""

import base64
import binascii
import io
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from PIL import Image, UnidentifiedImageError

from app.models.event import Event
from app.models.photo import Photo
from app.schemas.photo import PhotoCreateRequest, PhotoRead
from app.services import cloudinary_service

MAX_IMAGE_BYTES = 15 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _decode_photo_data_url(image_data: str) -> bytes:
    """Decode and verify an in-memory image export before sending it to storage."""
    header, separator, encoded = image_data.partition(",")
    if not separator or not header.startswith("data:") or ";base64" not in header:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="image_data must be a base64 image data URL.",
        )

    mime_type = header[5:].split(";", 1)[0].lower()
    if mime_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Only JPEG, PNG, and WebP photo exports are supported.",
        )

    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="image_data contains invalid base64.",
        ) from exc

    if not image_bytes or len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Photo export is empty or exceeds the 15 MB limit.",
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Unsupported image format.")
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="image_data does not contain a valid supported image.",
        ) from exc

    return image_bytes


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

    if not target_event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active event not found. Please verify the event code.",
        )

    image_bytes = _decode_photo_data_url(payload.image_data)
    public_id = f"photo_{uuid.uuid4().hex}"
    try:
        upload_result = await cloudinary_service.upload_photo_image(image_bytes, public_id)
    except RuntimeError as exc:
        status_code = (
            status.HTTP_502_BAD_GATEWAY
            if isinstance(exc, cloudinary_service.PhotoUploadError)
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        raise HTTPException(
            status_code=status_code,
            detail=str(exc),
        ) from exc

    image_url = upload_result.get("secure_url")
    uploaded_public_id = upload_result.get("public_id")
    if not image_url or not uploaded_public_id:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloudinary returned an incomplete photo upload result.",
        )
    thumbnail_url = cloudinary_service.build_preview_url(image_url)

    new_photo = Photo(
        event_id=target_event.id,
        guest_session_id=payload.guest_session_id,
        public_id=uploaded_public_id,
        uploader_name=payload.uploader_name.strip(),
        image_url=image_url,
        thumbnail_url=thumbnail_url,
        layout_type=payload.layout_type,
        status="approved",
        is_favorite=False,
        canvas_metadata=(
            payload.canvas_metadata.model_dump(mode="json")
            if payload.canvas_metadata
            else None
        ),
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
