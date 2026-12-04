"""
Integration tests for Guest photo upload endpoint (`POST /api/v1/photos/upload`).
"""

import base64
import io
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_jwt_token, hash_reset_token
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.models.user import User
from app.services.cloudinary_service import PhotoUploadError

MOCK_PHOTO_UPLOAD_RESULT = {
    "secure_url": "https://res.cloudinary.com/demo/image/upload/v1700000000/snapbooth/photos/test-photo.png",
    "public_id": "snapbooth/photos/test-photo",
    "resource_type": "image",
}

def _png_bytes() -> bytes:
    image = Image.new("RGB", (4, 4), color=(170, 45, 80))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _png_data_url(image_bytes: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(image_bytes).decode("ascii")


MINIMAL_PNG = _png_bytes()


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
        "app.services.cloudinary_service.upload_photo_image",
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
@pytest.mark.parametrize(
    ("image_format", "mime_type", "extension"),
    [
        ("PNG", "image/png", "png"),
        ("JPEG", "image/jpeg", "jpg"),
        ("WEBP", "image/webp", "webp"),
    ],
)
async def test_upload_accepts_supported_image_formats(
    async_client: AsyncClient,
    db_session: AsyncSession,
    image_format: str,
    mime_type: str,
    extension: str,
):
    _, _, token = await _seed_event_and_guest(db_session)
    image = Image.new("RGB", (4, 4), color=(18, 90, 160))
    buffer = io.BytesIO()
    image.save(buffer, format=image_format)
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)

    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post(
            "/api/v1/photos/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={
                "file": (
                    f"capture.{extension}",
                    buffer.getvalue(),
                    mime_type,
                )
            },
            data={"layout_type": "1x4"},
        )

    assert response.status_code == 201
    upload.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("provider_error", "expected_status"),
    [
        (PhotoUploadError("provider secret"), 502),
        (RuntimeError("provider secret"), 503),
    ],
)
async def test_upload_provider_failures_are_sanitized(
    async_client: AsyncClient,
    db_session: AsyncSession,
    provider_error: Exception,
    expected_status: int,
):
    _, _, token = await _seed_event_and_guest(db_session)
    upload = AsyncMock(side_effect=provider_error)

    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post(
            "/api/v1/photos/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("capture.png", MINIMAL_PNG, "image/png")},
            data={"layout_type": "1x4"},
        )

    assert response.status_code == expected_status
    assert "provider secret" not in response.text
    upload.assert_awaited_once()


@pytest.mark.asyncio
async def test_upload_guest_photo_moderated_event_sets_pending(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(db_session, is_moderated=True)

    with patch(
        "app.services.cloudinary_service.upload_photo_image",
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
    assert "image_url" not in resp.json()["data"]
    assert "thumbnail_url" not in resp.json()["data"]
    assert "public_id" not in resp.json()["data"]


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


@pytest.mark.asyncio
async def test_json_and_multipart_adapters_share_idempotent_submission(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    event, guest, token = await _seed_event_and_guest(db_session)
    event_code = event.event_code
    event_id = event.id
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)
    headers = {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": "guest-capture-1",
    }

    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        first = await async_client.post(
            "/api/v1/photos/upload",
            headers=headers,
            files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
            data={"layout_type": "1x4"},
        )
        retry = await async_client.post(
            "/api/v1/photos",
            headers=headers,
            json={
                "event_code": event_code,
                "guest_session_id": str(guest.id),
                "uploader_name": "Untrusted display name",
                "image_data": _png_data_url(MINIMAL_PNG),
                "layout_type": "1x4",
            },
        )

    assert first.status_code == 201
    assert retry.status_code == 200
    assert retry.json()["data"]["id"] == first.json()["data"]["id"]
    upload.assert_awaited_once()
    photo = await db_session.scalar(select(Photo).where(Photo.event_id == event_id))
    assert photo is not None
    assert photo.uploader_name == guest.display_name


@pytest.mark.asyncio
async def test_upload_rejects_mime_mismatch_and_corrupt_content_before_provider(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(db_session)
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)
    headers = {"Authorization": f"Bearer {token}"}

    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        mismatch = await async_client.post(
            "/api/v1/photos/upload",
            headers=headers,
            files={"file": ("strip.jpg", MINIMAL_PNG, "image/jpeg")},
            data={"layout_type": "1x4"},
        )
        corrupt = await async_client.post(
            "/api/v1/photos/upload",
            headers=headers,
            files={"file": ("strip.png", b"not an image", "image/png")},
            data={"layout_type": "1x4"},
        )

    assert mismatch.status_code == 422
    assert corrupt.status_code == 422
    upload.assert_not_awaited()


@pytest.mark.asyncio
async def test_upload_rejects_oversized_file_before_provider(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(db_session)
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)
    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post(
            "/api/v1/photos/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={
                "file": (
                    "large.png",
                    b"x" * (5 * 1024 * 1024 + 1),
                    "image/png",
                )
            },
            data={"layout_type": "1x4"},
        )

    assert response.status_code == 413
    upload.assert_not_awaited()


@pytest.mark.asyncio
async def test_idempotency_key_conflict_does_not_upload_again(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    event, _, token = await _seed_event_and_guest(db_session)
    event_code = event.event_code
    alternate_image = Image.new("RGB", (4, 4), color=(0, 0, 0))
    alternate_buffer = io.BytesIO()
    alternate_image.save(alternate_buffer, format="PNG")
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)
    headers = {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": "reused-key",
    }
    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        first = await async_client.post(
            "/api/v1/photos",
            headers=headers,
            json={
                "event_code": event_code,
                "uploader_name": "Guest",
                "image_data": _png_data_url(MINIMAL_PNG),
                "layout_type": "1x4",
            },
        )
        conflict = await async_client.post(
            "/api/v1/photos",
            headers=headers,
            json={
                "event_code": event_code,
                "uploader_name": "Guest",
                "image_data": _png_data_url(alternate_buffer.getvalue()),
                "layout_type": "1x4",
            },
        )

    assert first.status_code == 201
    assert conflict.status_code == 409
    upload.assert_awaited_once()


@pytest.mark.asyncio
async def test_cross_key_content_duplicate_and_deleted_match_are_safe(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    event, _, token = await _seed_event_and_guest(db_session)
    event_id = event.id
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)
    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        first = await async_client.post(
            "/api/v1/photos/upload",
            headers={
                "Authorization": f"Bearer {token}",
                "Idempotency-Key": "first-key",
            },
            files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
            data={"layout_type": "1x4"},
        )
        duplicate = await async_client.post(
            "/api/v1/photos/upload",
            headers={
                "Authorization": f"Bearer {token}",
                "Idempotency-Key": "alias-key",
            },
            files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
            data={"layout_type": "1x4"},
        )

    assert first.status_code == 201
    assert duplicate.status_code == 200
    assert duplicate.json()["data"]["id"] == first.json()["data"]["id"]
    upload.assert_awaited_once()

    photo = await db_session.scalar(
        select(Photo).where(Photo.event_id == event_id)
    )
    photo_id = photo.id
    photo.deleted_at = datetime.now(timezone.utc)
    await db_session.commit()
    gone = await async_client.post(
        "/api/v1/photos/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
        data={"layout_type": "1x4"},
    )
    assert gone.status_code == 410
    assert str(photo_id) not in gone.text
    assert MOCK_PHOTO_UPLOAD_RESULT["secure_url"] not in gone.text
    upload.assert_awaited_once()


@pytest.mark.asyncio
async def test_guest_cannot_submit_for_another_event_or_session(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    _, _, token = await _seed_event_and_guest(db_session)
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)
    headers = {"Authorization": f"Bearer {token}"}

    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        event_mismatch = await async_client.post(
            "/api/v1/photos",
            headers=headers,
            json={
                "event_id": str(uuid.uuid4()),
                "uploader_name": "Guest",
                "image_data": _png_data_url(MINIMAL_PNG),
            },
        )
        session_mismatch = await async_client.post(
            "/api/v1/photos",
            headers=headers,
            json={
                "event_code": "PHOTO99",
                "guest_session_id": str(uuid.uuid4()),
                "uploader_name": "Guest",
                "image_data": _png_data_url(MINIMAL_PNG),
            },
        )

    assert event_mismatch.status_code == 403
    assert session_mismatch.status_code == 403
    upload.assert_not_awaited()


@pytest.mark.asyncio
async def test_database_failure_compensates_cloudinary_and_logs_cleanup_failure(
    async_client: AsyncClient,
    db_session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
):
    _, _, token = await _seed_event_and_guest(db_session)
    upload = AsyncMock(return_value=MOCK_PHOTO_UPLOAD_RESULT)
    cleanup = AsyncMock(side_effect=RuntimeError("provider details must not leak"))
    original_commit = db_session.commit
    commit_count = 0

    async def fail_photo_commit():
        nonlocal commit_count
        commit_count += 1
        if commit_count == 2:
            raise RuntimeError("database unavailable")
        await original_commit()

    db_session.commit = fail_photo_commit
    with (
        patch("app.services.cloudinary_service.upload_photo_image", new=upload),
        patch("app.services.cloudinary_service.delete_asset_image", new=cleanup),
    ):
        response = await async_client.post(
            "/api/v1/photos/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("strip.png", MINIMAL_PNG, "image/png")},
            data={"layout_type": "1x4"},
        )

    db_session.commit = original_commit
    assert response.status_code == 500
    assert response.json()["message"] == "Could not save photo information."
    cleanup.assert_awaited_once_with(MOCK_PHOTO_UPLOAD_RESULT["public_id"])
    assert "operator reconciliation is required" in caplog.text
