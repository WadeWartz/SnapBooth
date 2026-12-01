"""
Photo endpoints for camera captures, multipart uploads, and event album retrieval.
"""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_guest
from app.core.responses import success_response
from app.db.session import get_db
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.schemas.photo import PhotoCreateRequest
from app.services import cloudinary_service, event_service, photo_service

router = APIRouter(prefix="/photos", tags=["Photos"])

MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}

ALLOWED_LAYOUTS = {
    "1x4",
    "2x2",
    "polaroid",
    "single",
}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_guest_photo(
    file: UploadFile = File(...),
    layout_type: str = Form(default="1x4"),
    db: AsyncSession = Depends(get_db),
    guest=Depends(require_guest),
):
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPEG, PNG and WEBP images are supported.",
        )

    if layout_type not in ALLOWED_LAYOUTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid photo layout.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size must not exceed 5 MB.",
        )

    try:
        guest_uuid = uuid.UUID(str(guest.guest_id))
        event_uuid = uuid.UUID(str(guest.event_id))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed guest session identifier.",
        )

    guest_result = await db.execute(
        select(GuestSession).where(
            GuestSession.id == guest_uuid,
            GuestSession.event_id == event_uuid,
        )
    )
    guest_session = guest_result.scalar_one_or_none()

    if guest_session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Guest session not found.",
        )

    event_result = await db.execute(
        select(Event).where(
            Event.id == event_uuid,
            Event.deleted_at.is_(None),
        )
    )
    event = event_result.scalar_one_or_none()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    now = datetime.now(timezone.utc)

    accepting, reason = event_service.is_event_accepting_guests(event, now=now)
    if not accepting:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=reason or "This event is not accepting uploads.",
        )

    allowed_layouts = event.allowed_layouts or ["1x4", "2x2"]

    if layout_type not in allowed_layouts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This layout is not allowed for the event.",
        )

    public_id = str(uuid.uuid4())

    upload_result = await cloudinary_service.upload_asset_image(
        file_bytes=content,
        public_id=public_id,
        folder="snapbooth/photos",
    )

    image_url = upload_result["secure_url"]
    cloudinary_public_id = upload_result["public_id"]

    thumbnail_url = cloudinary_service.build_preview_url(image_url)

    photo = Photo(
        event_id=event.id,
        guest_session_id=guest_session.id,
        public_id=cloudinary_public_id,
        uploader_name=guest_session.display_name,
        image_url=image_url,
        thumbnail_url=thumbnail_url,
        layout_type=layout_type,
        status="pending" if event.is_moderated else "approved",
    )

    try:
        db.add(photo)
        await db.commit()
        await db.refresh(photo)
    except Exception:
        await db.rollback()
        try:
            await cloudinary_service.delete_asset_image(
                cloudinary_public_id
            )
        except Exception:
            pass
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save photo information.",
        )

    return success_response(
        data={
            "id": str(photo.id),
            "image_url": photo.image_url,
            "thumbnail_url": photo.thumbnail_url,
            "status": photo.status,
            "layout_type": photo.layout_type,
        },
        message="Photo uploaded successfully.",
        status_code=status.HTTP_201_CREATED,
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Capture and Persist Photo")
async def create_photo(
    payload: PhotoCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Save a freshly captured photo strip/frame into the PostgreSQL database.
    """
    result = await photo_service.create_photo(db, payload)
    return success_response(
        data=result,
        message="Photo captured and saved to event album successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.get("/event/{event_id_or_code}", status_code=status.HTTP_200_OK, summary="List Event Photos")
async def list_event_photos(
    event_id_or_code: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve all photos associated with a specific event.
    """
    photos = await photo_service.get_event_photos(db, event_id_or_code)
    return success_response(
        data=photos,
        message="Event photos retrieved successfully",
        status_code=status.HTTP_200_OK,
    )
