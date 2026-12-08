"""Shared photo submission, Event album access, and explicit deletion logic."""

import base64
import binascii
import hashlib
import io
import logging
import uuid
import warnings
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy import desc, func, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import PhotoAlbumActor
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.models.photo_submission_key import PhotoSubmissionKey
from app.models.user import User
from app.schemas.auth import GuestPrincipal
from app.schemas.photo import CanvasMetadata, PhotoCreateRequest, PhotoRead
from app.services import cloudinary_service, event_service
from app.services.photo_outbox_service import (
    enqueue_cloudinary_cleanup,
    enqueue_photo_status_notification,
)

logger = logging.getLogger(__name__)

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_DATA_URL_CHARACTERS = 4 * ((MAX_IMAGE_BYTES + 2) // 3) + 128
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}
ALLOWED_LAYOUTS = {"1x4", "2x2", "polaroid", "single"}


@dataclass(frozen=True)
class AuthorizedSubmission:
    event: Event
    guest_session: GuestSession


@dataclass(frozen=True)
class PhotoSubmissionResult:
    photo: Photo
    created: bool


def decode_photo_data_url(image_data: str) -> tuple[bytes, str]:
    """Decode a bounded image data URL and return its declared MIME type."""
    header, separator, encoded = image_data.partition(",")
    if not separator or not header.startswith("data:") or ";base64" not in header:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="image_data must be a base64 image data URL.",
        )
    if len(image_data) > MAX_DATA_URL_CHARACTERS:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size must not exceed 5 MiB.",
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
    return image_bytes, mime_type


def validate_image_bytes(image_bytes: bytes, declared_mime: str) -> None:
    """Enforce the byte limit and verify the actual image format before provider I/O."""
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size must not exceed 5 MiB.",
        )
    expected_format = ALLOWED_IMAGE_TYPES.get(declared_mime.lower())
    if expected_format is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPEG, PNG and WebP images are supported.",
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(image_bytes)) as image:
                if image.format != expected_format:
                    raise ValueError("Image format does not match the declared MIME type.")
                image.verify()
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        SyntaxError,
        UnidentifiedImageError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The uploaded file is not a valid image matching its declared MIME type.",
        ) from exc


async def authorize_guest_submission(
    db: AsyncSession,
    guest: GuestPrincipal,
    *,
    event_id: Optional[uuid.UUID],
    event_code: Optional[str],
    guest_session_id: Optional[uuid.UUID] = None,
    layout_type: str,
) -> AuthorizedSubmission:
    """Validate token-backed GuestSession and Event before reading upload bytes."""
    try:
        token_guest_id = uuid.UUID(guest.guest_id)
        token_event_id = uuid.UUID(guest.event_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed guest session identifier.",
        ) from exc

    if guest_session_id is not None and guest_session_id != token_guest_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest session does not match the authenticated session.",
        )

    guest_result = await db.execute(
        select(GuestSession).where(
            GuestSession.id == token_guest_id,
            GuestSession.event_id == token_event_id,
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
            Event.id == token_event_id,
            Event.deleted_at.is_(None),
        )
    )
    event = event_result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    if event_id is not None and event_id != token_event_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest session is not authorized for this Event.",
        )
    if event_code:
        code_result = await db.execute(
            select(Event.id).where(
                Event.event_code == event_code.strip().upper(),
                Event.deleted_at.is_(None),
            )
        )
        code_event_id = code_result.scalar_one_or_none()
        if code_event_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found.",
            )
        if code_event_id != token_event_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Guest session is not authorized for this Event.",
            )

    accepting, _reason = event_service.is_event_accepting_guests(
        event,
        now=datetime.now(timezone.utc),
    )
    if not accepting:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This Event is not accepting photo uploads.",
        )
    if layout_type not in ALLOWED_LAYOUTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid photo layout.",
        )
    allowed_layouts = event.allowed_layouts or ["1x4", "2x2"]
    if layout_type not in allowed_layouts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This layout is not allowed for the Event.",
        )

    return AuthorizedSubmission(event=event, guest_session=guest_session)


async def _load_duplicate(
    db: AsyncSession,
    *,
    context: AuthorizedSubmission,
    payload_sha256: str,
    idempotency_key: Optional[str],
) -> Optional[Photo]:
    if idempotency_key:
        key_result = await db.execute(
            select(PhotoSubmissionKey).where(
                PhotoSubmissionKey.guest_session_id == context.guest_session.id,
                PhotoSubmissionKey.idempotency_key == idempotency_key,
            )
        )
        key_binding = key_result.scalar_one_or_none()
        if key_binding is not None:
            if key_binding.payload_sha256 != payload_sha256:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Idempotency-Key is already bound to different image content.",
                )
            photo_result = await db.execute(
                select(Photo).where(
                    Photo.id == key_binding.photo_id,
                    Photo.event_id == context.event.id,
                )
            )
            photo = photo_result.scalar_one_or_none()
            if photo is None or photo.deleted_at is not None:
                raise HTTPException(
                    status_code=status.HTTP_410_GONE,
                    detail="The matching photo is no longer available.",
                )
            return photo

    duplicate_result = await db.execute(
        select(Photo).where(
            Photo.event_id == context.event.id,
            Photo.guest_session_id == context.guest_session.id,
            Photo.content_sha256 == payload_sha256,
        )
    )
    photo = duplicate_result.scalar_one_or_none()
    if photo is None:
        return None
    if photo.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="The matching photo is no longer available.",
        )
    if idempotency_key:
        db.add(
            PhotoSubmissionKey(
                guest_session_id=context.guest_session.id,
                idempotency_key=idempotency_key,
                payload_sha256=payload_sha256,
                photo_id=photo.id,
            )
        )
    return photo


async def _cleanup_uploaded_media(public_id: str, *, photo_id: Optional[uuid.UUID]) -> None:
    try:
        await cloudinary_service.delete_asset_image(public_id)
    except Exception as exc:
        logger.error(
            "Cloudinary orphan cleanup failed; operator reconciliation is required.",
            extra={
                "cloudinary_public_id": public_id,
                "photo_id": str(photo_id) if photo_id else None,
                "error_type": type(exc).__name__,
            },
        )


async def submit_photo(
    db: AsyncSession,
    *,
    context: AuthorizedSubmission,
    guest: GuestPrincipal,
    image_bytes: bytes,
    declared_mime: str,
    layout_type: str,
    canvas_metadata: Optional[CanvasMetadata] = None,
    idempotency_key: Optional[str] = None,
) -> PhotoSubmissionResult:
    """Persist either upload adapter through the same Cloudinary/DB submission flow."""
    try:
        if (
            uuid.UUID(guest.guest_id) != context.guest_session.id
            or uuid.UUID(guest.event_id) != context.event.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Guest session is not authorized for this Event.",
            )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed guest session identifier.",
        ) from exc
    validate_image_bytes(image_bytes, declared_mime)
    if idempotency_key is not None:
        idempotency_key = idempotency_key.strip()
        if not idempotency_key or len(idempotency_key) > 128:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Idempotency-Key must contain between 1 and 128 characters.",
            )

    payload_sha256 = hashlib.sha256(image_bytes).hexdigest()
    try:
        duplicate = await _load_duplicate(
            db,
            context=context,
            payload_sha256=payload_sha256,
            idempotency_key=idempotency_key,
        )
        if duplicate is not None:
            await db.commit()
            return PhotoSubmissionResult(photo=duplicate, created=False)
    except IntegrityError:
        await db.rollback()
        duplicate = await _load_duplicate(
            db,
            context=context,
            payload_sha256=payload_sha256,
            idempotency_key=idempotency_key,
        )
        if duplicate is not None:
            await db.commit()
            return PhotoSubmissionResult(photo=duplicate, created=False)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not resolve the photo submission.",
        )

    await db.commit()
    public_id = f"photo_{uuid.uuid4().hex}"
    try:
        upload_result = await cloudinary_service.upload_photo_image(
            image_bytes,
            public_id,
        )
    except cloudinary_service.PhotoUploadError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Photo storage upload failed.",
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Photo storage is unavailable.",
        ) from exc

    image_url = upload_result.get("secure_url")
    uploaded_public_id = upload_result.get("public_id")
    if not image_url or not uploaded_public_id:
        if uploaded_public_id:
            await _cleanup_uploaded_media(uploaded_public_id, photo_id=None)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Photo storage returned an incomplete upload result.",
        )

    photo: Optional[Photo] = None
    persisted = False
    try:
        locked_event_result = await db.execute(
            select(Event)
            .where(
                Event.id == context.event.id,
                Event.deleted_at.is_(None),
            )
            .with_for_update()
        )
        current_event = locked_event_result.scalar_one_or_none()
        guest_result = await db.execute(
            select(GuestSession).where(
                GuestSession.id == context.guest_session.id,
                GuestSession.event_id == context.event.id,
            )
        )
        current_guest = guest_result.scalar_one_or_none()
        if current_event is None or current_guest is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event or Guest session is no longer available.",
            )
        accepting, _reason = event_service.is_event_accepting_guests(
            current_event,
            now=datetime.now(timezone.utc),
        )
        if not accepting:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This Event is no longer accepting photo uploads.",
            )
        if layout_type not in (current_event.allowed_layouts or ["1x4", "2x2"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This layout is no longer allowed for the Event.",
            )

        photo = Photo(
            event_id=current_event.id,
            guest_session_id=current_guest.id,
            public_id=uploaded_public_id,
            uploader_name=current_guest.display_name,
            image_url=image_url,
            thumbnail_url=cloudinary_service.build_preview_url(image_url),
            layout_type=layout_type,
            status="pending" if current_event.is_moderated else "approved",
            content_sha256=payload_sha256,
            canvas_metadata=(
                canvas_metadata.model_dump(mode="json")
                if canvas_metadata is not None
                else None
            ),
        )
        db.add(photo)
        await db.flush()
        if idempotency_key:
            db.add(
                PhotoSubmissionKey(
                    guest_session_id=current_guest.id,
                    idempotency_key=idempotency_key,
                    payload_sha256=payload_sha256,
                    photo_id=photo.id,
                )
            )
        if photo.status == "approved":
            enqueue_photo_status_notification(
                db,
                photo=photo,
                previous_status=None,
                new_status=photo.status,
            )
        await db.commit()
        persisted = True
        return PhotoSubmissionResult(photo=photo, created=True)
    except IntegrityError:
        await db.rollback()
        duplicate = await _load_duplicate(
            db,
            context=context,
            payload_sha256=payload_sha256,
            idempotency_key=idempotency_key,
        )
        if duplicate is not None:
            await db.commit()
            return PhotoSubmissionResult(photo=duplicate, created=False)
        logger.exception("Photo persistence failed after Cloudinary upload.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save photo information.",
        )
    except HTTPException:
        await db.rollback()
        raise
    except SQLAlchemyError as exc:
        await db.rollback()
        logger.exception("Photo persistence failed after Cloudinary upload.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save photo information.",
        ) from exc
    except Exception as exc:
        await db.rollback()
        logger.exception("Unexpected error while persisting uploaded photo.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save photo information.",
        ) from exc
    finally:
        if not persisted:
            await _cleanup_uploaded_media(
                uploaded_public_id,
                photo_id=photo.id if photo is not None else None,
            )


def serialize_submission(photo: Photo, *, multipart: bool = False) -> dict:
    """Return media identifiers only after moderation permits their disclosure."""
    if photo.status != "approved" or photo.deleted_at is not None:
        return {"id": str(photo.id), "status": photo.status}
    if multipart:
        return {
            "id": str(photo.id),
            "image_url": photo.image_url,
            "thumbnail_url": photo.thumbnail_url,
            "status": photo.status,
            "layout_type": photo.layout_type,
        }
    return PhotoRead.model_validate(photo).model_dump(mode="json")


def _serialize_album_photo(photo: Photo) -> dict:
    data = PhotoRead.model_validate(photo).model_dump(mode="json")
    if photo.status != "approved":
        data.pop("public_id", None)
        data.pop("image_url", None)
        data.pop("thumbnail_url", None)
    return data


async def _resolve_event(
    db: AsyncSession,
    event_identifier: str,
) -> Event:
    try:
        event_uuid = uuid.UUID(event_identifier)
    except ValueError:
        event_uuid = None

    if event_uuid is not None:
        result = await db.execute(
            select(Event).where(
                Event.id == event_uuid,
                Event.deleted_at.is_(None),
            )
        )
    else:
        result = await db.execute(
            select(Event).where(
                Event.event_code == event_identifier.strip().upper(),
                Event.deleted_at.is_(None),
            )
        )
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )
    return event


async def get_individual_download_photo(
    db: AsyncSession,
    photo_id: uuid.UUID,
    actor: PhotoAlbumActor,
) -> tuple[Photo, Event]:
    photo_result = await db.execute(select(Photo).where(Photo.id == photo_id))
    photo = photo_result.scalar_one_or_none()
    if photo is None or photo.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )

    event_result = await db.execute(
        select(Event).where(
            Event.id == photo.event_id,
            Event.deleted_at.is_(None),
        )
    )
    event = event_result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )

    if actor.guest is not None:
        try:
            guest_id = uuid.UUID(actor.guest.guest_id)
            guest_event_id = uuid.UUID(actor.guest.event_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed guest session identifier.",
            ) from exc

        if guest_event_id != event.id or photo.event_id != guest_event_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Guest session is not authorized for this Photo.",
            )
        guest_result = await db.execute(
            select(GuestSession).where(
                GuestSession.id == guest_id,
                GuestSession.event_id == event.id,
            )
        )
        if guest_result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Guest session not found.",
            )
        if event.status not in {"active", "locked", "archived"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This Event album is not available to Guests.",
            )
    elif actor.user is not None:
        if actor.user.role != "host" or actor.user.id != event.host_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to download this Photo.",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )

    if photo.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )
    return photo, event


async def get_host_album_download(
    db: AsyncSession,
    event_identifier: str,
    user: User,
) -> tuple[Event, list[uuid.UUID], dict[uuid.UUID, str]]:
    event = await _resolve_event(db, event_identifier)
    if user.role != "host" or user.id != event.host_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to download this Event album.",
        )

    result = await db.execute(
        select(Photo.id, Photo.image_url)
        .where(
            Photo.event_id == event.id,
            Photo.status == "approved",
            Photo.deleted_at.is_(None),
        )
        .order_by(desc(Photo.created_at), desc(Photo.id))
    )
    sources = result.all()
    photo_ids = [source.id for source in sources]
    if not photo_ids:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This Event album has no eligible photos.",
        )
    return event, photo_ids, {
        source.id: source.image_url for source in sources
    }


async def require_current_event_owner(
    db: AsyncSession,
    event_id: uuid.UUID,
    owner_host_id: uuid.UUID,
) -> Event:
    result = await db.execute(
        select(Event).where(
            Event.id == event_id,
            Event.host_id == owner_host_id,
            Event.deleted_at.is_(None),
        )
    )
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Download operation not found.",
        )
    return event


async def album_download_photos_remain_eligible(
    db: AsyncSession,
    event_id: uuid.UUID,
    photo_ids: list[uuid.UUID],
) -> bool:
    if not photo_ids:
        return False
    result = await db.execute(
        select(Photo.id).where(
            Photo.id.in_(photo_ids),
            Photo.event_id == event_id,
            Photo.status == "approved",
            Photo.deleted_at.is_(None),
        )
    )
    return len(result.scalars().all()) == len(set(photo_ids))


async def list_event_photos(
    db: AsyncSession,
    event_identifier: str,
    actor: PhotoAlbumActor,
    *,
    page: Optional[int] = None,
    size: Optional[int] = None,
) -> tuple[list[dict], int]:
    if (page is None) != (size is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="page and size must be supplied together.",
        )
    event = await _resolve_event(db, event_identifier)

    if actor.guest is not None:
        try:
            guest_id = uuid.UUID(actor.guest.guest_id)
            guest_event_id = uuid.UUID(actor.guest.event_id)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed guest session identifier.",
            ) from exc
        if guest_event_id != event.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Guest session is not authorized for this Event.",
            )
        guest_result = await db.execute(
            select(GuestSession).where(
                GuestSession.id == guest_id,
                GuestSession.event_id == event.id,
            )
        )
        if guest_result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Guest session not found.",
            )
        if event.status == "draft":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This Event album is not available to Guests.",
            )
    elif actor.user is not None:
        if actor.user.role != "host" or actor.user.id != event.host_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to view this Event album.",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )

    query = select(Photo).where(
        Photo.event_id == event.id,
        Photo.deleted_at.is_(None),
    )
    count_query = select(func.count()).select_from(Photo).where(
        Photo.event_id == event.id,
        Photo.deleted_at.is_(None),
    )
    if actor.guest is not None:
        query = query.where(Photo.status == "approved")
        count_query = count_query.where(Photo.status == "approved")
    total_result = await db.execute(count_query)
    total = int(total_result.scalar_one() or 0)
    query = query.order_by(desc(Photo.created_at), desc(Photo.id))
    if page is not None and size is not None:
        query = query.offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    return [_serialize_album_photo(photo) for photo in result.scalars().all()], total


async def delete_photo(
    db: AsyncSession,
    photo_id: uuid.UUID,
    user: User,
) -> tuple[Photo, bool, str]:
    result = await db.execute(
        select(Photo).where(Photo.id == photo_id).with_for_update()
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )
    event_result = await db.execute(select(Event).where(Event.id == photo.event_id))
    event = event_result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )
    if user.role != "admin" and (
        user.role != "host" or event.host_id != user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this photo.",
        )
    if photo.deleted_at is not None:
        cleanup_result = await db.execute(
            select(PhotoEventOutbox.delivered_at).where(
                PhotoEventOutbox.photo_id == photo.id,
                PhotoEventOutbox.work_type == "delete_cloudinary_media",
            )
            .order_by(desc(PhotoEventOutbox.created_at))
            .limit(1)
        )
        cleanup_delivered_at = cleanup_result.scalar_one_or_none()
        cleanup_state = "complete" if cleanup_delivered_at is not None else "accepted"
        return photo, False, cleanup_state

    photo.deleted_at = datetime.now(timezone.utc)
    enqueue_cloudinary_cleanup(db, photo=photo)
    if photo.status == "approved":
        enqueue_photo_status_notification(
            db,
            photo=photo,
            previous_status="approved",
            new_status="deleted",
        )
    try:
        await db.commit()
    except SQLAlchemyError as exc:
        await db.rollback()
        logger.exception("Photo soft-delete transaction failed.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete photo.",
        ) from exc
    return photo, True, "accepted"
