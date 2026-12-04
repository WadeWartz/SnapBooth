"""Regression tests for layout/frame metadata and edited-photo persistence."""

import base64
import io
import uuid
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from PIL import Image

from app.core.security import create_jwt_token, hash_reset_token
from app.models.asset import Asset
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.models.user import User


def _jpeg_data_url() -> str:
    image = Image.new("RGB", (16, 12), color=(170, 45, 80))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


async def _guest_token(db_session: AsyncSession, event: Event) -> str:
    guest_id = uuid.uuid4()
    token = create_jwt_token(
        subject=str(guest_id),
        role="guest",
        token_type="guest",
        expires_delta=timedelta(hours=1),
        extra_claims={"event_id": str(event.id), "nickname": "Photo Guest"},
    )
    db_session.add(
        GuestSession(
            id=guest_id,
            event_id=event.id,
            display_name="Photo Guest",
            token_hash=hash_reset_token(token),
        )
    )
    await db_session.flush()
    return token


@pytest.fixture()
async def photo_event(db_session: AsyncSession) -> Event:
    host = User(
        id=uuid.uuid4(),
        email="photo-host@snapbooth.test",
        hashed_password="test-hash",
        role="host",
        is_active=True,
        full_name="Photo Host",
    )
    db_session.add(host)
    await db_session.flush()
    event = Event(
        id=uuid.uuid4(),
        host_id=host.id,
        title="Photo Test",
        event_code="PHOTO01",
        qr_code_url="https://example.test/qr.png",
        status="active",
        allowed_layouts=["single", "2x2", "1x4"],
    )
    db_session.add(event)
    await db_session.flush()
    return event


@pytest.fixture()
async def frame_assets(db_session: AsyncSession) -> tuple[Asset, Asset]:
    active = Asset(
        id=uuid.uuid4(),
        name="Birthday frame",
        type="frame",
        file_url="https://cdn.test/birthday.png",
        preview_url=None,
        tags={"theme": ["birthday"], "mood": [], "color": []},
        is_active=True,
        is_system=True,
        public_id="frames/birthday",
    )
    inactive = Asset(
        id=uuid.uuid4(),
        name="Inactive frame",
        type="frame",
        file_url="https://cdn.test/inactive.png",
        tags={"theme": ["wedding"], "mood": [], "color": []},
        is_active=False,
        is_system=True,
        public_id="frames/inactive",
    )
    sticker = Asset(
        id=uuid.uuid4(),
        name="Sticker",
        type="sticker",
        file_url="https://cdn.test/sticker.png",
        tags={"theme": ["birthday"], "mood": [], "color": []},
        is_active=True,
        is_system=True,
        public_id="stickers/birthday",
    )
    db_session.add_all([active, inactive, sticker])
    await db_session.flush()
    return active, inactive


@pytest.mark.asyncio
async def test_layout_metadata_contains_supported_capture_shapes(async_client: AsyncClient):
    response = await async_client.get("/api/v1/layouts")
    assert response.status_code == 200
    data = response.json()["data"]
    layouts = {layout["id"]: layout for layout in data["items"]}
    assert set(layouts) == {"single", "2x2", "1x4", "polaroid"}
    assert layouts["single"]["capture_count"] == 1
    assert layouts["2x2"]["capture_count"] == 4
    assert layouts["1x4"]["capture_count"] == 4

    alias_response = await async_client.get("/api/layouts")
    assert alias_response.status_code == 200
    assert alias_response.json()["data"]["total"] == 4


@pytest.mark.asyncio
async def test_frames_endpoint_returns_only_active_frames(
    async_client: AsyncClient,
    frame_assets: tuple[Asset, Asset],
):
    response = await async_client.get("/api/v1/frames")
    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert [item["id"] for item in items] == [str(frame_assets[0].id)]
    assert items[0]["preview_url"] == items[0]["file_url"]
    assert items[0]["themes"] == ["birthday"]

    theme_response = await async_client.get("/api/frames", params={"theme": "birthday"})
    assert theme_response.status_code == 200
    assert theme_response.json()["data"]["total"] == 1


@pytest.mark.asyncio
async def test_photo_save_uploads_final_image_and_persists_metadata(
    async_client: AsyncClient,
    db_session: AsyncSession,
    photo_event: Event,
):
    token = await _guest_token(db_session, photo_event)
    upload = AsyncMock(
        return_value={
            "secure_url": "https://res.cloudinary.com/test/image/upload/v1/snapbooth/photos/final.jpg",
            "public_id": "snapbooth/photos/final",
        }
    )
    payload = {
        "event_code": photo_event.event_code,
        "uploader_name": "Guest",
        "image_data": _jpeg_data_url(),
        "layout_type": "2x2",
        "canvas_metadata": {
            "frame_id": str(uuid.uuid4()),
            "filter": "warm",
        },
    }

    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post(
            "/api/v1/photos",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )

    assert response.status_code == 201
    photo_result = response.json()["data"]
    assert photo_result["image_url"].startswith("https://res.cloudinary.com/")
    assert photo_result["thumbnail_url"].startswith("https://res.cloudinary.com/")
    assert photo_result["layout_type"] == "2x2"
    assert photo_result["canvas_metadata"]["filter"] == "warm"
    upload.assert_awaited_once()

    saved = await db_session.scalar(
        select(Photo).where(Photo.id == uuid.UUID(photo_result["id"]))
    )
    assert saved is not None
    assert saved.event_id == photo_event.id
    assert saved.image_url.startswith("https://res.cloudinary.com/")
    assert saved.canvas_metadata["filter"] == "warm"
    assert "base64" not in saved.image_url


@pytest.mark.asyncio
async def test_photo_json_requires_guest_credentials(
    async_client: AsyncClient,
    photo_event: Event,
):
    upload = AsyncMock()
    payload = {
        "event_code": photo_event.event_code,
        "uploader_name": "Guest",
        "image_data": _jpeg_data_url(),
    }
    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post("/api/v1/photos", json=payload)

    assert response.status_code == 401
    upload.assert_not_awaited()


@pytest.mark.asyncio
async def test_photo_json_enforces_five_mib_decoded_limit(
    async_client: AsyncClient,
    db_session: AsyncSession,
    photo_event: Event,
):
    token = await _guest_token(db_session, photo_event)
    oversized = base64.b64encode(b"x" * (5 * 1024 * 1024 + 1)).decode("ascii")
    upload = AsyncMock()
    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post(
            "/api/v1/photos",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "event_code": photo_event.event_code,
                "uploader_name": "Guest",
                "image_data": f"data:image/jpeg;base64,{oversized}",
            },
        )

    assert response.status_code == 413
    upload.assert_not_awaited()


@pytest.mark.asyncio
async def test_invalid_photo_payload_does_not_upload_or_persist(
    async_client: AsyncClient,
    db_session: AsyncSession,
    photo_event: Event,
):
    token = await _guest_token(db_session, photo_event)
    upload = AsyncMock()
    payload = {
        "event_code": photo_event.event_code,
        "uploader_name": "Guest",
        "image_data": "data:image/jpeg;base64,not-valid-base64!",
        "layout_type": "single",
    }
    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post(
            "/api/v1/photos",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )

    assert response.status_code == 422
    upload.assert_not_awaited()
    assert await db_session.scalar(select(Photo.id)) is None


@pytest.mark.asyncio
async def test_unknown_event_does_not_fall_back_to_another_event(
    async_client: AsyncClient,
    db_session: AsyncSession,
    photo_event: Event,
):
    token = await _guest_token(db_session, photo_event)
    upload = AsyncMock()
    payload = {
        "event_code": "UNKNOWN",
        "uploader_name": "Guest",
        "image_data": _jpeg_data_url(),
    }
    with patch("app.services.cloudinary_service.upload_photo_image", new=upload):
        response = await async_client.post(
            "/api/v1/photos",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )

    assert response.status_code == 404
    upload.assert_not_awaited()
    assert await db_session.scalar(select(Photo.id)) is None


@pytest.mark.asyncio
async def test_missing_cloudinary_configuration_returns_failure_without_photo_row(
    async_client: AsyncClient,
    db_session: AsyncSession,
    photo_event: Event,
):
    token = await _guest_token(db_session, photo_event)
    async def missing_configuration(*_args, **_kwargs):
        raise RuntimeError("Cloudinary photo storage is not configured.")

    payload = {
        "event_code": photo_event.event_code,
        "uploader_name": "Guest",
        "image_data": _jpeg_data_url(),
    }
    with patch(
        "app.services.cloudinary_service.upload_photo_image",
        new=missing_configuration,
    ):
        response = await async_client.post(
            "/api/v1/photos",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )

    assert response.status_code == 503
    assert response.json()["message"] == "Photo storage is unavailable."
    assert await db_session.scalar(select(Photo.id)) is None


@pytest.mark.asyncio
async def test_placeholder_cloudinary_credentials_are_rejected_without_upload(
    async_client: AsyncClient,
    db_session: AsyncSession,
    photo_event: Event,
    monkeypatch: pytest.MonkeyPatch,
):
    token = await _guest_token(db_session, photo_event)
    from app.services import cloudinary_service

    monkeypatch.setattr(cloudinary_service.settings, "CLOUDINARY_CLOUD_NAME", "demo")
    monkeypatch.setattr(cloudinary_service.settings, "CLOUDINARY_API_KEY", "your_api_key")
    monkeypatch.setattr(cloudinary_service.settings, "CLOUDINARY_API_SECRET", "your_api_secret")
    payload = {
        "event_code": photo_event.event_code,
        "uploader_name": "Guest",
        "image_data": _jpeg_data_url(),
    }

    response = await async_client.post(
        "/api/v1/photos",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )

    assert response.status_code == 503
    assert response.json()["message"] == "Photo storage is unavailable."
    assert await db_session.scalar(select(Photo.id)) is None


@pytest.mark.asyncio
async def test_cloudinary_upload_failure_returns_gateway_error_without_photo_row(
    async_client: AsyncClient,
    db_session: AsyncSession,
    photo_event: Event,
):
    token = await _guest_token(db_session, photo_event)
    async def upload_failure(*_args, **_kwargs):
        from app.services.cloudinary_service import PhotoUploadError

        raise PhotoUploadError("Cloudinary photo upload failed.")

    payload = {
        "event_code": photo_event.event_code,
        "uploader_name": "Guest",
        "image_data": _jpeg_data_url(),
    }
    with patch(
        "app.services.cloudinary_service.upload_photo_image",
        new=upload_failure,
    ):
        response = await async_client.post(
            "/api/v1/photos",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )

    assert response.status_code == 502
    assert response.json()["message"] == "Photo storage upload failed."
    assert await db_session.scalar(select(Photo.id)) is None
