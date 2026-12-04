"""Photo submission adapters, Event album access, and explicit Photo deletion."""

import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    PhotoAlbumActor,
    require_guest,
    require_host,
    require_photo_album_actor,
)
from app.core.responses import success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import GuestPrincipal
from app.schemas.photo import PhotoCreateRequest
from app.services import photo_service

router = APIRouter(prefix="/photos", tags=["Photos"])
MAX_FILE_SIZE = 5 * 1024 * 1024


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_guest_photo(
    file: UploadFile = File(...),
    layout_type: str = Form(default="1x4"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
    guest: GuestPrincipal = Depends(require_guest),
):
    context = await photo_service.authorize_guest_submission(
        db,
        guest,
        event_id=None,
        event_code=None,
        layout_type=layout_type,
    )
    content = await file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size must not exceed 5 MiB.",
        )
    result = await photo_service.submit_photo(
        db,
        context=context,
        guest=guest,
        image_bytes=content,
        declared_mime=file.content_type or "",
        layout_type=layout_type,
        idempotency_key=idempotency_key,
    )
    return success_response(
        data=photo_service.serialize_submission(result.photo, multipart=True),
        message=(
            "Photo uploaded successfully."
            if result.created
            else "Existing photo returned."
        ),
        status_code=(
            status.HTTP_201_CREATED
            if result.created
            else status.HTTP_200_OK
        ),
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Capture and Persist Photo")
async def create_photo(
    payload: PhotoCreateRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
    guest: GuestPrincipal = Depends(require_guest),
):
    """Persist a finalized guest photo using the shared submission service."""
    context = await photo_service.authorize_guest_submission(
        db,
        guest,
        event_id=payload.event_id,
        event_code=payload.event_code,
        guest_session_id=payload.guest_session_id,
        layout_type=payload.layout_type,
    )
    image_bytes, declared_mime = photo_service.decode_photo_data_url(
        payload.image_data
    )
    result = await photo_service.submit_photo(
        db,
        context=context,
        guest=guest,
        image_bytes=image_bytes,
        declared_mime=declared_mime,
        layout_type=payload.layout_type,
        canvas_metadata=payload.canvas_metadata,
        idempotency_key=idempotency_key,
    )
    return success_response(
        data=photo_service.serialize_submission(result.photo),
        message=(
            "Photo captured and saved to event album successfully."
            if result.created
            else "Existing photo returned."
        ),
        status_code=(
            status.HTTP_201_CREATED
            if result.created
            else status.HTTP_200_OK
        ),
    )


@router.get(
    "/event/{event_id_or_code}",
    status_code=status.HTTP_200_OK,
    summary="List Event Photos",
)
async def list_event_photos(
    event_id_or_code: str,
    page: int | None = Query(default=None, ge=1),
    size: int | None = Query(default=None, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    actor: PhotoAlbumActor = Depends(require_photo_album_actor),
):
    """Return the authorized Guest or Host view of an Event album."""
    photos, total = await photo_service.list_event_photos(
        db,
        event_id_or_code,
        actor,
        page=page,
        size=size,
    )
    result = success_response(
        data=photos,
        message="Event photos retrieved successfully.",
        status_code=status.HTTP_200_OK,
    )
    if page is not None and size is not None:
        result.headers["X-Page"] = str(page)
        result.headers["X-Page-Size"] = str(size)
        result.headers["X-Total-Count"] = str(total)
    return result


@router.delete("/{photo_id}", status_code=status.HTTP_202_ACCEPTED)
async def remove_photo(
    photo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_host),
):
    """Soft-delete a Photo and enqueue its remote cleanup in the same transaction."""
    photo, deleted, cleanup_state = await photo_service.delete_photo(
        db,
        photo_id,
        user,
    )
    return success_response(
        data={
            "id": str(photo.id),
            "deleted": deleted or photo.deleted_at is not None,
            "cleanup_state": cleanup_state,
        },
        message="Photo deletion accepted.",
        status_code=status.HTTP_202_ACCEPTED,
    )
