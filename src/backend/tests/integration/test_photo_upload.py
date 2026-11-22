"""
Integration tests for Guest photo upload endpoint (`POST /api/v1/photos/upload`).
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_jwt_token, hash_reset_token
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.user import User

MOCK_PHOTO_UPLOAD_RESULT = {
    "secure_url": "https://res.cloudinary.com/demo/image/upload/v1700000000/snapbooth/photos/test-photo.png",
    "public_id": "snapbooth/photos/test-photo",
    "resource_type": "image",
}

MINIMAL_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00"
    b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)


async def _seed_event_and_guest(
    db_session: AsyncSession,
    *,
    event_status: str = "active",
    is_moderated: bool = False,
    allowed_layouts: list[str] | None = None,
    deleted_at: datetime | None = None,
) -> tuple[Event, GuestSession, str]:
    host = User(
        id=uuid.uuid4(),
        email=f"host-{uuid.uuid4().hex[:8]}@snapbooth.local",
        hashed_password="$2b$12$fakehash",
        role="host",
        is_active=True,
        full_name="Photo Test Host",
    )
    db_session.add(host)
    await db_session.flush()

    event = Event(
        id=uuid.uuid4(),
        host_id=host.id,
        title="Camera Capture Event",
        event_code=uuid.uuid4().hex[:8].upper(),
        qr_code_url="https://res.cloudinary.com/demo/image/upload/qr.png",
        status=event_status,
        is_moderated=is_moderated,
        allowed_layouts=allowed_layouts if allowed_layouts is not None else ["1x4", "2x2"],
        deleted_at=deleted_at,
    )
    db_session.add(event)
    await db_session.flush()

    guest_id = uuid.uuid4()
    token = create_jwt_token(
        subject=str(guest_id),
        role="guest",
        token_type="guest",
        expires_delta=timedelta(hours=2),
        extra_claims={
            "event_id": str(event.id),
            "nickname": "Guest Tester",
        },
    )
    guest_session = GuestSession(
        id=guest_id,
        event_id=event.id,
        display_name="Guest Tester",
        token_hash=hash_reset_token(token),
    )
    db_session.add(guest_session)
    await db_session.commit()

    return event, guest_session, token


@pytest.mark.asyncio
async def test_upload_guest_photo_success_approved(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(db_session, is_moderated=False)

    with patch(
        "app.services.cloudinary_service.upload_asset_image",
        new=AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT),
    ):
        resp = await async_client.post(
            "/api/v1/photos/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
            data={"layout_type": "1x4"},
        )

    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["status"] == "approved"
    assert body["data"]["layout_type"] == "1x4"
    assert body["data"]["image_url"] == MOCK_PHOTO_UPLOAD_RESULT["secure_url"]


@pytest.mark.asyncio
async def test_upload_guest_photo_moderated_event_sets_pending(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(db_session, is_moderated=True)

    with patch(
        "app.services.cloudinary_service.upload_asset_image",
        new=AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT),
    ):
        resp = await async_client.post(
            "/api/v1/photos/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
            data={"layout_type": "2x2"},
        )

    assert resp.status_code == 201
    assert resp.json()["data"]["status"] == "pending"


@pytest.mark.asyncio
@pytest.mark.parametrize("event_status", ["draft", "locked", "archived"])
async def test_upload_guest_photo_rejects_non_active_event(
    async_client: AsyncClient,
    db_session: AsyncSession,
    event_status: str,
):
    _, _, token = await _seed_event_and_guest(db_session, event_status=event_status)

    resp = await async_client.post(
        "/api/v1/photos/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
        data={"layout_type": "1x4"},
    )

    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_upload_guest_photo_rejects_deleted_event(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(
        db_session,
        event_status="active",
        deleted_at=datetime.now(timezone.utc),
    )

    resp = await async_client.post(
        "/api/v1/photos/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
        data={"layout_type": "1x4"},
    )

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_upload_guest_photo_validation_errors(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(
        db_session,
        allowed_layouts=["1x4"],
    )
    headers = {"Authorization": f"Bearer {token}"}

    # Unsupported content type
    resp = await async_client.post(
        "/api/v1/photos/upload",
        headers=headers,
        files={"file": ("doc.txt", b"hello", "text/plain")},
        data={"layout_type": "1x4"},
    )
    assert resp.status_code == 400

    # Disallowed layout for this event
    resp = await async_client.post(
        "/api/v1/photos/upload",
        headers=headers,
        files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
        data={"layout_type": "polaroid"},
    )
    assert resp.status_code == 400

    # Empty file
    resp = await async_client.post(
        "/api/v1/photos/upload",
        headers=headers,
        files={"file": ("empty.png", b"", "image/png")},
        data={"layout_type": "1x4"},
    )
    assert resp.status_code == 400

    # Missing auth token
    resp = await async_client.post(
        "/api/v1/photos/upload",
        files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
        data={"layout_type": "1x4"},
    )
    assert resp.status_code == 401
