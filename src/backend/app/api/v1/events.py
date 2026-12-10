"""
REST API Router for Photobooth Session & Event Management (SB-63).

Endpoints:
- POST   /api/v1/events                       — Create event & upload QR code (US1)
- GET    /api/v1/events                       — Paginated & filtered Host event list (US2)
- GET    /api/v1/events/code/{event_code}     — Public Guest lookup by event_code (US4)
- POST   /api/v1/events/code/{event_code}/join— Frictionless Guest join onboarding (US4)
- GET    /api/v1/events/{event_id}            — Get full event details (US2)
- PATCH  /api/v1/events/{event_id}            — Update mutable event configuration (US2)
- PUT    /api/v1/events/{event_id}            — Update mutable event configuration (US2)
- POST   /api/v1/events/{event_id}/qr         — Regenerate Cloudinary QR code (US2)
- PATCH  /api/v1/events/{event_id}/status     — Transition lifecycle status (US3)
- DELETE /api/v1/events/{event_id}            — Soft-delete event (US3)
"""

import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_host
from app.core.responses import success_response
from app.db.session import get_db
from app.models.photo import Photo
from app.models.user import User
from app.schemas.event import (
    EventCreateRequest,
    EventStatusUpdateRequest,
    EventUpdateRequest,
    GuestJoinRequest,
)
from app.schemas.photo import PhotoModerationStatusUpdateRequest
from app.services import event_service

router = APIRouter(prefix="/events", tags=["Events"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreateRequest,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Create a new photobooth event session with an 8-character code and cloud QR image."""
    result = await event_service.create_event(db, current_user, payload)
    return success_response(
        data=result,
        message="Event created successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.get("", status_code=status.HTTP_200_OK)
async def list_events(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """List non-deleted events owned by the authenticated Host (or all events for Admin)."""
    result = await event_service.list_events(
        db=db,
        user=current_user,
        page=page,
        size=size,
        status_filter=status_filter,
    )
    return success_response(
        data=result,
        message="Events retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/code/{event_code}", status_code=status.HTTP_200_OK)
async def get_public_event_by_code(
    event_code: str,
    db: AsyncSession = Depends(get_db),
):
    """Public lookup of an event's photobooth studio configuration by its 8-character code."""
    result = await event_service.get_public_event_by_code(db, event_code)
    return success_response(
        data=result,
        message="Event retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.post("/code/{event_code}/join", status_code=status.HTTP_201_CREATED)
async def join_event_by_code(
    event_code: str,
    payload: Optional[GuestJoinRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Join an active photobooth event via event_code, persisting GuestSession and issuing Guest JWT."""
    join_payload = payload or GuestJoinRequest()
    result = await event_service.join_event_by_code(db, event_code, join_payload)
    return success_response(
        data=result,
        message="Guest session created successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.get("/{event_id}", status_code=status.HTTP_200_OK)
async def get_event(
    event_id: uuid.UUID,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve full details of a specific event for its owning Host or an Admin."""
    event = await event_service.get_event_for_host_or_admin(db, event_id, current_user)
    return success_response(
        data=event_service.to_event_read(event),
        message="Event retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.patch("/{event_id}", status_code=status.HTTP_200_OK)
@router.put("/{event_id}", status_code=status.HTTP_200_OK)
async def update_event(
    event_id: uuid.UUID,
    payload: EventUpdateRequest,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Update mutable configuration parameters of an existing event."""
    result = await event_service.update_event(db, event_id, current_user, payload)
    return success_response(
        data=result,
        message="Event updated successfully",
        status_code=status.HTTP_200_OK,
    )


@router.post("/{event_id}/qr", status_code=status.HTTP_200_OK)
async def regenerate_event_qr(
    event_id: uuid.UUID,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Regenerate the static QR code image for an event and upload to Cloudinary."""
    result = await event_service.regenerate_event_qr(db, event_id, current_user)
    return success_response(
        data=result,
        message="Event QR code regenerated successfully",
        status_code=status.HTTP_200_OK,
    )


@router.patch("/{event_id}/status", status_code=status.HTTP_200_OK)
async def update_event_status(
    event_id: uuid.UUID,
    payload: EventStatusUpdateRequest,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Transition an event's lifecycle status across draft, active, locked, and archived."""
    result = await event_service.update_event_status(db, event_id, current_user, payload)
    return success_response(
        data=result,
        message="Event status updated successfully",
        status_code=status.HTTP_200_OK,
    )


@router.delete("/{event_id}", status_code=status.HTTP_200_OK)
async def delete_event(
    event_id: uuid.UUID,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete an event so it is hidden from listings and guest access."""
    result = await event_service.soft_delete_event(db, event_id, current_user)
    return success_response(
        data=result,
        message="Event deleted successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/{event_id}/moderation/photos", status_code=status.HTTP_200_OK)
async def list_event_moderation_photos(
    event_id: uuid.UUID,
    status_filter: Optional[Literal["pending", "approved", "rejected", "hidden"]] = Query(
        default=None,
        alias="status",
    ),
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """List non-deleted photos for an event so its owning Host or an Admin can moderate them."""
    event = await event_service.get_event_for_host_or_admin(db, event_id, current_user)
    stmt = select(Photo).where(
        Photo.event_id == event.id,
        Photo.deleted_at.is_(None),
    )
    if status_filter is not None:
        stmt = stmt.where(Photo.status == status_filter)
    stmt = stmt.order_by(Photo.created_at.desc())

    rows = (await db.execute(stmt)).scalars().all()
    items = [
        {
            "id": str(photo.id),
            "event_id": str(photo.event_id),
            "uploader_name": photo.uploader_name,
            "image_url": photo.image_url,
            "thumbnail_url": photo.thumbnail_url,
            "status": photo.status,
            "created_at": photo.created_at.isoformat(),
        }
        for photo in rows
    ]
    return success_response(
        data=items,
        message="Event moderation photos retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.patch("/{event_id}/moderation/photos/{photo_id}", status_code=status.HTTP_200_OK)
async def update_event_photo_moderation_status(
    event_id: uuid.UUID,
    photo_id: uuid.UUID,
    payload: PhotoModerationStatusUpdateRequest,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Allow the owning Host or an Admin to approve, reject, hide, or restore an event photo."""
    event = await event_service.get_event_for_host_or_admin(db, event_id, current_user)
    result = await db.execute(
        select(Photo).where(
            Photo.id == photo_id,
            Photo.event_id == event.id,
            Photo.deleted_at.is_(None),
        )
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found in this event.",
        )

    if payload.status == "hidden":
        if photo.status != "hidden":
            photo.status_before_hidden = photo.status
        photo.status = "hidden"
    else:
        photo.status = payload.status
        photo.status_before_hidden = None

    await db.commit()
    await db.refresh(photo)

    return success_response(
        data={
            "id": str(photo.id),
            "status": photo.status,
        },
        message="Photo moderation status updated successfully",
        status_code=status.HTTP_200_OK,
    )
