"""
Business logic service for Photobooth Session & Event Management (SB-63).

Handles:
- Cryptographically random 8-character uppercase alphanumeric event_code generation
- In-memory QR code PNG generation and zero-disk Cloudinary upload
- Host/Admin Event CRUD, pagination, ownership authorization, and QR regeneration
- Event lifecycle state transitions (draft, active, locked, archived) and soft deletion
- Public event lookup by code and GuestSession onboarding with scoped Guest JWT issuance
"""

import io
import secrets
import struct
import uuid
import zlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_jwt_token, hash_reset_token
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.models.user import User
from app.schemas.auth import GuestPrincipal
from app.schemas.event import (
    EventCreateRequest,
    EventListResponse,
    EventPublicRead,
    EventRead,
    EventStatusUpdateRequest,
    EventUpdateRequest,
    GuestJoinRequest,
    GuestJoinResponse,
)
from app.services import cloudinary_service
from app.services.auth_service import generate_fallback_nickname
from app.services.photo_outbox_service import enqueue_event_unavailable

try:
    import qrcode
    _HAS_QRCODE = True
except ImportError:  # pragma: no cover - fallback when qrcode is not installed locally
    qrcode = None  # type: ignore[assignment]
    _HAS_QRCODE = False

EVENT_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
EVENT_CODE_LENGTH = 8
VALID_EVENT_STATUSES = {"draft", "active", "locked", "archived"}


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Normalize a datetime instance to timezone-aware UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _generate_minimal_png_bytes(payload_text: str) -> bytes:
    """
    Generate a valid in-memory PNG byte stream using only Python stdlib (zlib + struct)
    when the optional `qrcode[pil]` package is not installed in an offline environment.
    """
    width, height = 64, 64
    raw_rows = bytearray()
    seed_bytes = payload_text.encode("utf-8")
    for y in range(height):
        raw_rows.append(0)  # Filter type 0 (None)
        for x in range(width):
            bit = (seed_bytes[(x + y) % len(seed_bytes)] >> (x % 8)) & 1
            pixel = 0 if bit else 255
            raw_rows.extend((pixel, pixel, pixel))

    def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows))
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def render_qr_code_png_bytes(join_url: str) -> bytes:
    """
    Render a static QR code PNG image strictly in memory (`io.BytesIO`) without
    writing any temporary file to local disk (Constitution Principle 1.2).
    """
    buf = io.BytesIO()
    if _HAS_QRCODE and qrcode is not None:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=4,
        )
        qr.add_data(join_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img.save(buf, format="PNG")
        return buf.getvalue()

    buf.write(_generate_minimal_png_bytes(join_url))
    return buf.getvalue()


async def generate_unique_event_code(
    db: AsyncSession,
    max_retries: int = 10,
) -> str:
    """
    Generate a unique 8-character uppercase alphanumeric event_code, verifying
    against the `events` table with a bounded retry loop.
    """
    for _ in range(max_retries):
        candidate = "".join(
            secrets.choice(EVENT_CODE_ALPHABET) for _ in range(EVENT_CODE_LENGTH)
        )
        existing = await db.execute(
            select(Event.id).where(Event.event_code == candidate)
        )
        if existing.scalar_one_or_none() is None:
            return candidate

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Could not generate a unique event code after multiple attempts.",
    )


async def upload_event_qr_code(event_code: str) -> str:
    """
    Build the guest join link for `event_code`, render its QR PNG in RAM,
    upload directly to Cloudinary, and return the resulting `secure_url`.
    """
    base_url = settings.FRONTEND_URL.rstrip("/")
    join_url = f"{base_url}/join/{event_code}"
    png_bytes = render_qr_code_png_bytes(join_url)

    try:
        upload_result = await cloudinary_service.upload_asset_image(
            file_bytes=png_bytes,
            public_id=f"qr_{event_code}",
            folder="snapbooth/qrcodes",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to upload event QR code to cloud storage: {exc}",
        ) from exc

    secure_url = upload_result.get("secure_url")
    if not secure_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloud storage did not return a valid QR code URL.",
        )
    return str(secure_url)


def is_event_accepting_guests(
    event: Event,
    now: Optional[datetime] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Check whether an Event is currently eligible to accept new Guest sessions.
    Returns `(is_accepting, rejection_reason)`.
    """
    current_time = _ensure_utc(now) or datetime.now(timezone.utc)

    if event.is_deleted:
        return False, "Event is no longer available."

    if event.status != "active":
        return (
            False,
            f"Event is currently '{event.status}' and is not accepting guest sessions.",
        )

    start_time = _ensure_utc(event.start_time)
    if start_time is not None and current_time < start_time:
        return False, "Event has not started yet."

    end_time = _ensure_utc(event.end_time)
    if end_time is not None and current_time > end_time:
        return False, "Event has already ended."

    return True, None


async def get_event_counts(
    db: AsyncSession,
    event_ids: list[uuid.UUID],
) -> tuple[dict[uuid.UUID, int], dict[uuid.UUID, int]]:
    """Return `(guest_counts, photo_counts)` keyed by `event_id` for non-deleted photos and guest sessions."""
    if not event_ids:
        return {}, {}

    guest_rows = (
        await db.execute(
            select(GuestSession.event_id, func.count(GuestSession.id))
            .where(GuestSession.event_id.in_(event_ids))
            .group_by(GuestSession.event_id)
        )
    ).all()
    photo_rows = (
        await db.execute(
            select(Photo.event_id, func.count(Photo.id))
            .where(
                Photo.event_id.in_(event_ids),
                Photo.deleted_at.is_(None),
            )
            .group_by(Photo.event_id)
        )
    ).all()
    guest_counts = {event_id: int(count or 0) for event_id, count in guest_rows}
    photo_counts = {event_id: int(count or 0) for event_id, count in photo_rows}
    return guest_counts, photo_counts


def to_event_read(
    event: Event,
    guest_count: int = 0,
    photo_count: int = 0,
) -> EventRead:
    """Convert an Event ORM instance into an EventRead schema."""
    return EventRead(
        id=event.id,
        host_id=event.host_id,
        title=event.title,
        description=event.description,
        event_code=event.event_code,
        qr_code_url=event.qr_code_url,
        status=event.status,  # type: ignore[arg-type]
        is_moderated=event.is_moderated,
        countdown_sec=event.countdown_sec,
        allowed_layouts=list(event.allowed_layouts or ["1x4", "2x2"]),
        start_time=_ensure_utc(event.start_time),
        end_time=_ensure_utc(event.end_time),
        created_at=_ensure_utc(event.created_at) or datetime.now(timezone.utc),
        updated_at=_ensure_utc(event.updated_at) or datetime.now(timezone.utc),
        guest_count=guest_count,
        photo_count=photo_count,
    )


def to_event_public_read(
    event: Event,
    now: Optional[datetime] = None,
) -> EventPublicRead:
    """Convert an Event ORM instance into a public Guest-facing EventPublicRead schema."""
    accepting, _ = is_event_accepting_guests(event, now=now)
    return EventPublicRead(
        id=event.id,
        title=event.title,
        description=event.description,
        event_code=event.event_code,
        status=event.status,  # type: ignore[arg-type]
        is_moderated=event.is_moderated,
        countdown_sec=event.countdown_sec,
        allowed_layouts=list(event.allowed_layouts or ["1x4", "2x2"]),
        start_time=_ensure_utc(event.start_time),
        end_time=_ensure_utc(event.end_time),
        is_accepting_guests=accepting,
    )


async def create_event(
    db: AsyncSession,
    host: User,
    payload: EventCreateRequest,
) -> EventRead:
    """Create a new photobooth event, generate its 8-char code, and upload its QR image to Cloudinary."""
    event_code = await generate_unique_event_code(db)
    qr_code_url = await upload_event_qr_code(event_code)

    now = datetime.now(timezone.utc)
    new_event = Event(
        host_id=host.id,
        title=payload.title,
        description=payload.description,
        event_code=event_code,
        qr_code_url=qr_code_url,
        status=payload.status,
        is_moderated=payload.is_moderated,
        countdown_sec=payload.countdown_sec,
        allowed_layouts=list(payload.allowed_layouts),
        start_time=payload.start_time,
        end_time=payload.end_time,
        created_at=now,
        updated_at=now,
    )
    db.add(new_event)
    await db.flush()
    await db.refresh(new_event)

    return to_event_read(new_event)


async def list_events(
    db: AsyncSession,
    user: User,
    page: int = 1,
    size: int = 10,
    status_filter: Optional[str] = None,
) -> EventListResponse:
    """Return a paginated list of non-deleted events owned by `user` (or all events for Admin)."""
    if page < 1:
        page = 1
    if size < 1:
        size = 10
    if size > 100:
        size = 100

    query = select(Event).where(Event.deleted_at.is_(None))
    if user.role != "admin":
        query = query.where(Event.host_id == user.id)

    if status_filter is not None:
        normalized_status = status_filter.strip().lower()
        if normalized_status not in VALID_EVENT_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid status filter '{status_filter}'. Allowed values: draft, active, locked, archived.",
            )
        query = query.where(Event.status == normalized_status)

    count_query = select(func.count()).select_from(query.subquery())
    total_res = await db.execute(count_query)
    total = int(total_res.scalar_one() or 0)

    offset = (page - 1) * size
    items_query = query.order_by(Event.created_at.desc()).offset(offset).limit(size)
    res = await db.execute(items_query)
    events = res.scalars().all()
    guest_counts, photo_counts = await get_event_counts(db, [e.id for e in events])

    return EventListResponse(
        items=[
            to_event_read(
                e,
                guest_count=guest_counts.get(e.id, 0),
                photo_count=photo_counts.get(e.id, 0),
            )
            for e in events
        ],
        total=total,
        page=page,
        size=size,
    )


async def get_event_read_for_host_or_admin(
    db: AsyncSession,
    event_id: uuid.UUID,
    user: User,
) -> EventRead:
    """Fetch a non-deleted Event with live guest and photo counts."""
    event = await get_event_for_host_or_admin(db, event_id, user)
    guest_counts, photo_counts = await get_event_counts(db, [event.id])
    return to_event_read(
        event,
        guest_count=guest_counts.get(event.id, 0),
        photo_count=photo_counts.get(event.id, 0),
    )


async def get_event_for_host_or_admin(
    db: AsyncSession,
    event_id: uuid.UUID,
    user: User,
) -> Event:
    """Fetch a non-deleted Event by ID and enforce owner-or-admin authorization."""
    res = await db.execute(
        select(Event).where(Event.id == event_id, Event.deleted_at.is_(None))
    )
    event = res.scalar_one_or_none()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    if user.role != "admin" and event.host_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access or modify this event.",
        )

    return event


async def update_event(
    db: AsyncSession,
    event_id: uuid.UUID,
    user: User,
    payload: EventUpdateRequest,
) -> EventRead:
    """Update mutable event configuration fields for an owning Host or Admin."""
    event = await get_event_for_host_or_admin(db, event_id, user)

    if event.status == "archived" and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Archived events are read-only and cannot be modified by standard Hosts.",
        )

    fields_set = payload.model_fields_set

    new_start = (
        payload.start_time
        if "start_time" in fields_set
        else _ensure_utc(event.start_time)
    )
    new_end = (
        payload.end_time
        if "end_time" in fields_set
        else _ensure_utc(event.end_time)
    )
    if new_start is not None and new_end is not None and new_end <= new_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_time must be strictly later than start_time.",
        )

    if "title" in fields_set and payload.title is not None:
        event.title = payload.title
    if "description" in fields_set:
        event.description = payload.description
    if "status" in fields_set and payload.status is not None:
        event.status = payload.status
    if "is_moderated" in fields_set and payload.is_moderated is not None:
        event.is_moderated = payload.is_moderated
    if "countdown_sec" in fields_set and payload.countdown_sec is not None:
        event.countdown_sec = payload.countdown_sec
    if "allowed_layouts" in fields_set and payload.allowed_layouts is not None:
        event.allowed_layouts = list(payload.allowed_layouts)
    if "start_time" in fields_set:
        event.start_time = new_start
    if "end_time" in fields_set:
        event.end_time = new_end

    event.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(event)

    guest_counts, photo_counts = await get_event_counts(db, [event.id])
    return to_event_read(
        event,
        guest_count=guest_counts.get(event.id, 0),
        photo_count=photo_counts.get(event.id, 0),
    )


async def update_event_status(
    db: AsyncSession,
    event_id: uuid.UUID,
    user: User,
    payload: EventStatusUpdateRequest,
) -> EventRead:
    """Transition an event's lifecycle status across draft, active, locked, and archived."""
    event = await get_event_for_host_or_admin(db, event_id, user)

    if (
        event.status == "archived"
        and payload.status != "archived"
        and user.role != "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Archived events cannot be reopened without Administrator privileges.",
        )

    event.status = payload.status
    event.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(event)

    guest_counts, photo_counts = await get_event_counts(db, [event.id])
    return to_event_read(
        event,
        guest_count=guest_counts.get(event.id, 0),
        photo_count=photo_counts.get(event.id, 0),
    )


async def regenerate_event_qr(
    db: AsyncSession,
    event_id: uuid.UUID,
    user: User,
) -> EventRead:
    """Regenerate the static QR code image in RAM and upload to Cloudinary."""
    event = await get_event_for_host_or_admin(db, event_id, user)
    event.qr_code_url = await upload_event_qr_code(event.event_code)
    event.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(event)

    guest_counts, photo_counts = await get_event_counts(db, [event.id])
    return to_event_read(
        event,
        guest_count=guest_counts.get(event.id, 0),
        photo_count=photo_counts.get(event.id, 0),
    )


async def soft_delete_event(
    db: AsyncSession,
    event_id: uuid.UUID,
    user: User,
) -> dict:
    """Soft-delete an event by setting deleted_at and archiving its status."""
    event = await get_event_for_host_or_admin(db, event_id, user)
    now = datetime.now(timezone.utc)
    event.deleted_at = now
    event.updated_at = now
    event.status = "archived"
    enqueue_event_unavailable(db, event_id=event.id)
    await db.flush()

    return {"id": str(event.id), "deleted": True}


async def _find_non_deleted_event_by_code(
    db: AsyncSession,
    event_code: str,
) -> Event:
    """Normalize `event_code` and fetch the corresponding non-deleted Event or raise 404."""
    normalized_code = event_code.strip().upper()
    if not normalized_code:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    res = await db.execute(
        select(Event).where(
            Event.event_code == normalized_code,
            Event.deleted_at.is_(None),
        )
    )
    event = res.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active event found for code '{normalized_code}'.",
        )
    return event


async def get_public_event_by_code(
    db: AsyncSession,
    event_code: str,
) -> EventPublicRead:
    """Lookup public event configuration by 8-character event_code."""
    event = await _find_non_deleted_event_by_code(db, event_code)
    return to_event_public_read(event)


async def join_event_by_code(
    db: AsyncSession,
    event_code: str,
    payload: GuestJoinRequest,
) -> GuestJoinResponse:
    """
    Onboard a Guest into an active, in-schedule event via `event_code`,
    persisting a `GuestSession` record and issuing an event-scoped Guest JWT.
    """
    event = await _find_non_deleted_event_by_code(db, event_code)
    now = datetime.now(timezone.utc)

    accepting, reason = is_event_accepting_guests(event, now=now)
    if not accepting:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=reason or "Target event is not accepting new guest sessions.",
        )

    nickname = (
        payload.display_name
        if payload.display_name
        else generate_fallback_nickname()
    )
    session_uuid = uuid.uuid4()
    guest_id = str(session_uuid)
    event_id_str = str(event.id)

    expires_delta = timedelta(hours=settings.GUEST_TOKEN_EXPIRE_HOURS)
    token = create_jwt_token(
        subject=guest_id,
        role="guest",
        token_type="guest",
        expires_delta=expires_delta,
        extra_claims={
            "event_id": event_id_str,
            "nickname": nickname,
        },
    )

    guest_session = GuestSession(
        id=session_uuid,
        event_id=event.id,
        display_name=nickname,
        device_fingerprint=payload.device_fingerprint,
        token_hash=hash_reset_token(token),
        joined_at=now,
        last_active_at=now,
    )
    db.add(guest_session)
    await db.flush()

    principal = GuestPrincipal(
        guest_id=guest_id,
        event_id=event_id_str,
        nickname=nickname,
        role="guest",
    )

    return GuestJoinResponse(
        access_token=token,
        token_type="bearer",
        expires_in=int(expires_delta.total_seconds()),
        session_id=session_uuid,
        guest=principal,
        event=to_event_public_read(event, now=now),
    )
