"""Photo submission adapters, Event album access, and explicit Photo deletion."""

import uuid

import httpx
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    PhotoAlbumActor,
    require_guest,
    require_host,
    require_photo_album_actor,
)
from app.core.responses import success_response
from app.core.responses import error_response
from app.db.session import get_db
from app.models.moderation import Report
from app.models.photo import Photo
from app.models.user import User
from app.schemas.auth import GuestPrincipal
from app.schemas.download import DownloadOperationData
from app.schemas.photo import PhotoCreateRequest, PhotoReportCreateRequest
from app.services.cloudinary_service import (
    MediaCapacityError,
    MediaFetchError,
)
from app.services.download_service import (
    DownloadAdmissionUnavailable,
    DownloadManager,
    DownloadOperation,
    DownloadOperationNotFound,
    DownloadPhotoSource,
    DownloadSourceUnavailable,
    InvalidByteRange,
    parse_byte_range,
    photo_filename,
)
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


def _download_manager(request: Request) -> DownloadManager:
    manager = getattr(request.app.state, "download_manager", None)
    if manager is None or not manager.operational:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Photo download capacity is not configured.",
        )
    return manager


def _operation_data(
    operation: DownloadOperation,
    *,
    include_empty_download_url: bool = False,
) -> dict:
    values = {
        "operation_id": operation.operation_id,
        "event_id": operation.event_id,
        "state": operation.state,
        "processed_photos": operation.processed_photos,
        "total_photos": operation.total_photos,
        "state_transitions": operation.state_transitions,
        "partial": operation.partial,
        "skipped_photos": operation.skipped_photos,
    }
    if operation.state == "ready":
        values["download_url"] = (
            f"/api/v1/photos/downloads/{operation.operation_id}/file"
        )
    elif include_empty_download_url:
        values["download_url"] = None
    if operation.state == "failed":
        values["failure"] = {
            "code": operation.failure_code or "generation_failed",
            "message": operation.failure_message or "Archive generation failed.",
        }
    return DownloadOperationData.model_validate(values).model_dump(
        mode="json",
        exclude_none=not include_empty_download_url,
    )


def _require_host_role(user: User) -> None:
    if user.role != "host":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An owning Host account is required.",
        )


@router.get(
    "/{photo_id}/download",
    status_code=status.HTTP_200_OK,
    summary="Download an Approved Event Photo",
)
async def download_individual_photo(
    photo_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    actor: PhotoAlbumActor = Depends(require_photo_album_actor),
):
    photo, _event = await photo_service.get_individual_download_photo(
        db,
        photo_id,
        actor,
    )
    manager = _download_manager(request)
    try:
        media = await manager.fetch_media(photo.image_url)
    except DownloadAdmissionUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Photo download capacity is not available.",
        ) from exc
    except MediaCapacityError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The source image exceeds configured download capacity.",
        ) from exc
    except (
        MediaFetchError,
        DownloadSourceUnavailable,
        httpx.TimeoutException,
        httpx.TransportError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The source image is unavailable.",
        ) from exc

    filename = photo_filename(photo.id, media.content_type)
    return Response(
        content=media.content,
        media_type=media.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Length": str(len(media.content)),
        },
    )


@router.post(
    "/event/{event_id_or_code}/downloads",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Create an Event Album Download",
)
async def create_album_download(
    event_id_or_code: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_host),
):
    _require_host_role(user)
    event, photo_ids, photo_urls = await photo_service.get_host_album_download(
        db,
        event_id_or_code,
        user,
    )
    manager = _download_manager(request)
    resolved_event_id = event.id

    async def source_loader(
        event_id: uuid.UUID,
        photo_id: uuid.UUID,
    ) -> DownloadPhotoSource | None:
        if event_id != resolved_event_id:
            return None
        image_url = photo_urls.get(photo_id)
        if image_url is None:
            return None
        return DownloadPhotoSource(photo_id=photo_id, image_url=image_url)

    try:
        operation = await manager.create_operation(
            event_id=resolved_event_id,
            owner_host_id=user.id,
            photo_ids=photo_ids,
            source_loader=source_loader,
        )
    except DownloadAdmissionUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Album download capacity is temporarily unavailable.",
        ) from exc

    return success_response(
        data=_operation_data(operation, include_empty_download_url=True),
        message="Album download operation accepted.",
        status_code=status.HTTP_202_ACCEPTED,
    )


@router.get(
    "/downloads/{operation_id}",
    status_code=status.HTTP_200_OK,
    summary="Read Event Album Download Status",
)
async def read_album_download_status(
    operation_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_host),
):
    _require_host_role(user)
    manager = _download_manager(request)
    try:
        operation = await manager.get_operation_for_owner(
            operation_id,
            user.id,
        )
    except DownloadOperationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Download operation not found.",
        ) from exc

    await photo_service.require_current_event_owner(
        db,
        operation.event_id,
        user.id,
    )
    try:
        operation = await manager.get_operation(
            operation_id,
            event_id=operation.event_id,
            owner_host_id=user.id,
        )
    except DownloadOperationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Download operation not found.",
        ) from exc

    return success_response(
        data=_operation_data(operation),
        message="Download operation status retrieved.",
    )


@router.get(
    "/downloads/{operation_id}/file",
    status_code=status.HTTP_200_OK,
    summary="Download or Resume an Event Album Archive",
)
async def download_album_archive(
    operation_id: uuid.UUID,
    request: Request,
    range_header: str | None = Header(default=None, alias="Range"),
    if_range: str | None = Header(default=None, alias="If-Range"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_host),
):
    _require_host_role(user)
    manager = _download_manager(request)
    try:
        operation = await manager.get_operation_for_owner(
            operation_id,
            user.id,
        )
    except DownloadOperationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Download operation not found.",
        ) from exc

    try:
        await photo_service.require_current_event_owner(
            db,
            operation.event_id,
            user.id,
        )
    except HTTPException as exc:
        if (
            exc.status_code == status.HTTP_404_NOT_FOUND
            and operation.state == "ready"
        ):
            await manager.invalidate(operation)
        raise
    if operation.state == "failed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The archive operation failed.",
        )
    if operation.state != "ready" or operation.archive_buffer is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The archive is not ready.",
        )

    eligible = await photo_service.album_download_photos_remain_eligible(
        db,
        operation.event_id,
        operation.photo_ids,
    )
    if not eligible:
        await manager.invalidate(operation)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The archive is no longer eligible for download.",
        )

    try:
        byte_range = parse_byte_range(
            range_header,
            operation.archive_size,
            if_range=if_range,
            etag=operation.etag,
        )
    except InvalidByteRange as exc:
        response = error_response(
            message="The requested byte range is invalid.",
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
        )
        response.headers["Content-Range"] = (
            f"bytes */{operation.archive_size}"
        )
        return response

    try:
        await manager.reserve_transfer(operation)
    except DownloadOperationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Download operation not found.",
        ) from exc
    except DownloadAdmissionUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Archive transfer capacity is temporarily unavailable.",
        ) from exc

    if byte_range is None:
        start, end = 0, operation.archive_size - 1
        response_status = status.HTTP_200_OK
    else:
        start, end = byte_range
        response_status = status.HTTP_206_PARTIAL_CONTENT

    headers = {
        "Content-Type": "application/zip",
        "Content-Disposition": (
            "attachment; filename="
            f'"snapbooth_event_{operation.event_id}.zip"'
        ),
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
        "ETag": operation.etag or "",
        "Accept-Ranges": "bytes",
        "Content-Length": str(end - start + 1),
    }
    if byte_range is not None:
        headers["Content-Range"] = (
            f"bytes {start}-{end}/{operation.archive_size}"
        )

    async def response_body():
        async for chunk in manager.iter_archive(operation, start, end):
            yield chunk

    return StreamingResponse(
        response_body(),
        status_code=response_status,
        media_type="application/zip",
        headers=headers,
    )


@router.post(
    "/{photo_id}/reports",
    status_code=status.HTTP_201_CREATED,
    summary="Report a Photo Violation",
)
async def report_photo(
    photo_id: uuid.UUID,
    payload: PhotoReportCreateRequest,
    db: AsyncSession = Depends(get_db),
    guest: GuestPrincipal = Depends(require_guest),
):
    """Allow an authenticated Guest to report a photo within their active event."""
    result = await db.execute(
        select(Photo).where(Photo.id == photo_id, Photo.deleted_at.is_(None))
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )
    if str(photo.event_id) != str(guest.event_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only report photos belonging to your current event.",
        )

    reporter_name = (guest.nickname or "Guest").strip()[:60] or "Guest"
    report = Report(
        photo_id=photo.id,
        reporter_name=reporter_name,
        reason=payload.reason,
        status="pending",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    return success_response(
        data={
            "id": str(report.id),
            "photo_id": str(report.photo_id),
            "reporter_name": report.reporter_name,
            "reason": report.reason,
            "status": report.status,
            "created_at": report.created_at.isoformat(),
        },
        message="Photo report submitted successfully.",
        status_code=status.HTTP_201_CREATED,
    )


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
