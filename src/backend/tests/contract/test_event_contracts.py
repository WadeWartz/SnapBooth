"""
Contract tests for Photobooth Session & Event Management API (`/api/v1/events`).
Verifies standardized response envelopes (`{"success", "data", "message"}`) and
input validation rules (FR-001, FR-002, FR-015).
"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


async def _register_and_get_token(client: AsyncClient, email: str = "event-contract@example.com") -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "ValidPassword!123",
            "full_name": "Event Contract Host",
            "terms_accepted": True,
        },
    )
    assert resp.status_code == 201
    return resp.json()["data"]["access_token"]


@pytest.mark.asyncio
async def test_event_creation_envelope_and_validation_errors(async_client: AsyncClient):
    """Verify uniform JSON envelope on valid event creation and 401/403/422 errors."""
    # 1. Unauthenticated request -> 401 envelope
    unauth_resp = await async_client.post(
        "/api/v1/events",
        json={"title": "Unauthorized Event"},
    )
    assert unauth_resp.status_code == 401
    unauth_body = unauth_resp.json()
    assert set(unauth_body.keys()) == {"success", "data", "message"}
    assert unauth_body["success"] is False
    assert unauth_body["data"] is None

    # 2. Guest token attempting Host event creation -> 403 envelope
    guest_resp = await async_client.post(
        "/api/v1/auth/guest",
        json={"event_id": "DEMO1234", "nickname": "SneakyGuest"},
    )
    guest_token = guest_resp.json()["data"]["access_token"]
    forbidden_resp = await async_client.post(
        "/api/v1/events",
        headers={"Authorization": f"Bearer {guest_token}"},
        json={"title": "Guest Created Event"},
    )
    assert forbidden_resp.status_code == 403
    forbidden_body = forbidden_resp.json()
    assert set(forbidden_body.keys()) == {"success", "data", "message"}
    assert forbidden_body["success"] is False

    # 3. Invalid studio configurations -> 422 envelope
    host_token = await _register_and_get_token(async_client)
    headers = {"Authorization": f"Bearer {host_token}"}

    # 3a. Invalid countdown_sec (7 not in {3, 5, 10})
    bad_countdown = await async_client.post(
        "/api/v1/events",
        headers=headers,
        json={"title": "Invalid Countdown", "countdown_sec": 7},
    )
    assert bad_countdown.status_code == 422
    assert bad_countdown.json()["success"] is False

    # 3b. Empty allowed_layouts
    empty_layouts = await async_client.post(
        "/api/v1/events",
        headers=headers,
        json={"title": "Empty Layouts", "allowed_layouts": []},
    )
    assert empty_layouts.status_code == 422
    assert empty_layouts.json()["success"] is False

    # 3c. Unsupported layout type
    bad_layout = await async_client.post(
        "/api/v1/events",
        headers=headers,
        json={"title": "Bad Layout", "allowed_layouts": ["3x3"]},
    )
    assert bad_layout.status_code == 422
    assert bad_layout.json()["success"] is False

    # 3d. end_time earlier than or equal to start_time
    bad_schedule = await async_client.post(
        "/api/v1/events",
        headers=headers,
        json={
            "title": "Backwards Schedule",
            "start_time": "2026-11-20T18:00:00Z",
            "end_time": "2026-11-20T10:00:00Z",
        },
    )
    assert bad_schedule.status_code == 422
    assert bad_schedule.json()["success"] is False

    # 4. Valid event creation -> 201 uniform envelope with expected schema keys
    mock_qr_upload = AsyncMock(
        return_value={
            "secure_url": "https://res.cloudinary.com/demo/image/upload/v1/snapbooth/qrcodes/qr_CONTRACT.png",
            "public_id": "snapbooth/qrcodes/qr_CONTRACT",
            "resource_type": "image",
        }
    )
    with patch("app.services.cloudinary_service.upload_asset_image", new=mock_qr_upload):
        valid_resp = await async_client.post(
            "/api/v1/events",
            headers=headers,
            json={"title": "Contract Wedding 2026"},
        )
    assert valid_resp.status_code == 201
    valid_body = valid_resp.json()
    assert set(valid_body.keys()) == {"success", "data", "message"}
    assert valid_body["success"] is True
    data = valid_body["data"]
    expected_keys = {
        "id",
        "host_id",
        "title",
        "description",
        "event_code",
        "qr_code_url",
        "status",
        "is_moderated",
        "countdown_sec",
        "allowed_layouts",
        "start_time",
        "end_time",
        "created_at",
        "updated_at",
        "guest_count",
        "photo_count",
    }
    assert expected_keys.issubset(set(data.keys()))
    assert len(data["event_code"]) == 8
    assert data["event_code"].isupper()
    assert data["qr_code_url"].startswith("https://res.cloudinary.com/")
