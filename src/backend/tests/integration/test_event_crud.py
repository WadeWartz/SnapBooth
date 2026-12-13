"""
Integration tests for Host Event Creation, Listing, Detail, Update, and QR Regeneration (US1 & US2).
"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User


async def _register_host(client: AsyncClient, email: str, name: str = "Event Host") -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": name,
            "terms_accepted": True,
        },
    )
    assert resp.status_code == 201
    return resp.json()["data"]


@pytest.mark.asyncio
async def test_create_event_with_defaults_and_custom_settings(async_client: AsyncClient):
    """US1: Verify Host can create events with default and custom parameters and in-memory Cloudinary QR upload."""
    host_data = await _register_host(async_client, "us1-host@example.com")
    headers = {"Authorization": f"Bearer {host_data['access_token']}"}

    mock_qr_upload = AsyncMock(
        return_value={
            "secure_url": "https://res.cloudinary.com/demo/image/upload/v1/snapbooth/qrcodes/qr_CUSTOM01.png",
            "public_id": "snapbooth/qrcodes/qr_CUSTOM01",
            "resource_type": "image",
        }
    )

    with patch("app.services.cloudinary_service.upload_asset_image", new=mock_qr_upload):
        # 1. Event with default parameters
        default_resp = await async_client.post(
            "/api/v1/events",
            headers=headers,
            json={"title": "  Default Birthday Party  "},
        )
        assert default_resp.status_code == 201
        default_event = default_resp.json()["data"]
        assert default_event["title"] == "Default Birthday Party"
        assert default_event["status"] == "draft"
        assert default_event["countdown_sec"] == 5
        assert default_event["allowed_layouts"] == ["1x4", "2x2"]
        assert default_event["is_moderated"] is False
        assert len(default_event["event_code"]) == 8
        assert default_event["qr_code_url"].startswith("https://res.cloudinary.com/")

        # Verify in-memory PNG bytes were passed to upload_asset_image
        call_kwargs = mock_qr_upload.call_args.kwargs
        assert call_kwargs["file_bytes"].startswith(b"\x89PNG\r\n\x1a\n")
        assert call_kwargs["folder"] == "snapbooth/qrcodes"

        # 2. Event with custom studio configuration and deduplicated layouts
        custom_resp = await async_client.post(
            "/api/v1/events",
            headers=headers,
            json={
                "title": "Duy & Trang Wedding",
                "description": "Outdoor vintage celebration",
                "status": "active",
                "is_moderated": True,
                "countdown_sec": 10,
                "allowed_layouts": ["polaroid", "1x4", "polaroid", "single"],
                "start_time": "2026-12-01T10:00:00Z",
                "end_time": "2026-12-01T22:00:00Z",
            },
        )
        assert custom_resp.status_code == 201
        custom_event = custom_resp.json()["data"]
        assert custom_event["title"] == "Duy & Trang Wedding"
        assert custom_event["description"] == "Outdoor vintage celebration"
        assert custom_event["status"] == "active"
        assert custom_event["is_moderated"] is True
        assert custom_event["countdown_sec"] == 10
        assert custom_event["allowed_layouts"] == ["polaroid", "1x4", "single"]
        assert custom_event["event_code"] != default_event["event_code"]


@pytest.mark.asyncio
async def test_list_get_update_and_regenerate_qr_with_owner_isolation(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    """US2: Verify Host listing (pagination + status filter), owner isolation, updates, QR regeneration, and Admin access."""
    host_a = await _register_host(async_client, "host-a@example.com", "Host A")
    host_b = await _register_host(async_client, "host-b@example.com", "Host B")
    headers_a = {"Authorization": f"Bearer {host_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {host_b['access_token']}"}

    # Seed an Admin user as well
    admin = User(
        email="admin-events@example.com",
        hashed_password=hash_password("AdminPass!123"),
        full_name="System Admin",
        role="admin",
        oauth_provider="local",
        is_active=True,
    )
    db_session.add(admin)
    await db_session.flush()
    admin_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "admin-events@example.com", "password": "AdminPass!123"},
    )
    headers_admin = {"Authorization": f"Bearer {admin_login.json()['data']['access_token']}"}

    # Host A creates 2 draft events and 1 active event
    mock_qr_upload = AsyncMock(
        return_value={
            "secure_url": "https://res.cloudinary.com/demo/image/upload/v1/snapbooth/qrcodes/qr_CRUD.png",
            "public_id": "snapbooth/qrcodes/qr_CRUD",
            "resource_type": "image",
        }
    )
    with patch("app.services.cloudinary_service.upload_asset_image", new=mock_qr_upload):
        ev1 = (
            await async_client.post(
                "/api/v1/events", headers=headers_a, json={"title": "A Draft 1", "status": "draft"}
            )
        ).json()["data"]
        await async_client.post(
            "/api/v1/events", headers=headers_a, json={"title": "A Draft 2", "status": "draft"}
        )
        await async_client.post(
            "/api/v1/events", headers=headers_a, json={"title": "A Active 1", "status": "active"}
        )

        # Host B creates 1 event
        await async_client.post(
            "/api/v1/events", headers=headers_b, json={"title": "B Event 1", "status": "active"}
        )

    # 1. Host A lists own events with pagination and status filter
    list_a = await async_client.get("/api/v1/events?page=1&size=2", headers=headers_a)
    assert list_a.status_code == 200
    assert list_a.json()["data"]["total"] == 3
    assert len(list_a.json()["data"]["items"]) == 2

    draft_a = await async_client.get("/api/v1/events?status=draft", headers=headers_a)
    assert draft_a.status_code == 200
    assert draft_a.json()["data"]["total"] == 2

    # 2. Host B cannot view, update, or regenerate QR for Host A's event -> 403 Forbidden
    event_id = ev1["id"]
    assert (await async_client.get(f"/api/v1/events/{event_id}", headers=headers_b)).status_code == 403
    assert (
        await async_client.patch(
            f"/api/v1/events/{event_id}",
            headers=headers_b,
            json={"title": "Hijacked Title"},
        )
    ).status_code == 403
    assert (await async_client.post(f"/api/v1/events/{event_id}/qr", headers=headers_b)).status_code == 403

    # 3. Host A updates configuration of their own event
    patch_resp = await async_client.patch(
        f"/api/v1/events/{event_id}",
        headers=headers_a,
        json={
            "title": "A Draft 1 Updated",
            "countdown_sec": 3,
            "allowed_layouts": ["2x2", "polaroid"],
            "is_moderated": True,
            "start_time": "2026-11-15T08:00:00Z",
            "end_time": "2026-11-15T20:00:00Z",
        },
    )
    assert patch_resp.status_code == 200
    updated_data = patch_resp.json()["data"]
    assert updated_data["title"] == "A Draft 1 Updated"
    assert updated_data["countdown_sec"] == 3
    assert updated_data["allowed_layouts"] == ["2x2", "polaroid"]
    assert updated_data["is_moderated"] is True

    # 4. Updating only end_time to a timestamp earlier than existing start_time fails with 400
    bad_time_update = await async_client.patch(
        f"/api/v1/events/{event_id}",
        headers=headers_a,
        json={"end_time": "2026-11-15T07:00:00Z"},
    )
    assert bad_time_update.status_code == 400

    # 5. Host A regenerates QR code
    regen_mock = AsyncMock(
        return_value={
            "secure_url": "https://res.cloudinary.com/demo/image/upload/v999/snapbooth/qrcodes/regenerated.png",
            "public_id": "snapbooth/qrcodes/regenerated",
            "resource_type": "image",
        }
    )
    with patch("app.services.cloudinary_service.upload_asset_image", new=regen_mock):
        qr_resp = await async_client.post(f"/api/v1/events/{event_id}/qr", headers=headers_a)
    assert qr_resp.status_code == 200
    assert (
        qr_resp.json()["data"]["qr_code_url"]
        == "https://res.cloudinary.com/demo/image/upload/v999/snapbooth/qrcodes/regenerated.png"
    )

    # 6. Admin can inspect any Host's event and see all 4 events in list
    admin_get = await async_client.get(f"/api/v1/events/{event_id}", headers=headers_admin)
    assert admin_get.status_code == 200
    admin_list = await async_client.get("/api/v1/events", headers=headers_admin)
    assert admin_list.status_code == 200
    assert admin_list.json()["data"]["total"] == 4
