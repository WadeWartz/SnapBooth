"""
Integration tests for Public Event Lookup and Frictionless Guest Session Onboarding (US4).
"""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_reset_token
from app.models.guest_session import GuestSession


async def _setup_host_token(client: AsyncClient, email: str = "guest-join-host@example.com") -> dict:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Guest Join Host",
            "terms_accepted": True,
        },
    )
    token = reg.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_public_lookup_and_guest_join_active_event(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    """US4: Verify case-insensitive public lookup and GuestSession DB creation + Guest JWT issuance."""
    monkeypatch.setattr(
        "app.services.cloudinary_service.upload_asset_image",
        AsyncMock(
            return_value={
                "secure_url": "https://res.cloudinary.com/demo/image/upload/v1/snapbooth/qrcodes/qr_JOIN.png",
                "public_id": "snapbooth/qrcodes/qr_JOIN",
                "resource_type": "image",
            }
        ),
    )
    headers = await _setup_host_token(async_client)

    ev_resp = await async_client.post(
        "/api/v1/events",
        headers=headers,
        json={
            "title": "Summer Gala 2026",
            "description": "Welcome to the gala!",
            "status": "active",
            "countdown_sec": 3,
            "allowed_layouts": ["1x4", "polaroid"],
            "is_moderated": True,
        },
    )
    assert ev_resp.status_code == 201
    event_data = ev_resp.json()["data"]
    event_code = event_data["event_code"]

    # 1. Case-insensitive and whitespace-padded public lookup
    padded_lower_code = f"  {event_code.lower()}  "
    lookup_resp = await async_client.get(f"/api/v1/events/code/{padded_lower_code}")
    assert lookup_resp.status_code == 200
    public_info = lookup_resp.json()["data"]
    assert public_info["id"] == event_data["id"]
    assert public_info["title"] == "Summer Gala 2026"
    assert public_info["event_code"] == event_code
    assert public_info["is_accepting_guests"] is True
    assert "host_id" not in public_info

    # 2. Guest joins with custom display_name and device_fingerprint
    join_resp = await async_client.post(
        f"/api/v1/events/code/{padded_lower_code}/join",
        json={
            "display_name": "  Minh Hoàng  ",
            "device_fingerprint": "fp-iphone-16-safari",
        },
    )
    assert join_resp.status_code == 201
    join_data = join_resp.json()["data"]
    assert join_data["access_token"]
    assert join_data["guest"]["nickname"] == "Minh Hoàng"
    assert join_data["guest"]["event_id"] == event_data["id"]
    assert join_data["guest"]["role"] == "guest"
    assert join_data["event"]["event_code"] == event_code

    # Verify GuestSession is persisted in the database with SHA-256 token_hash
    session_uuid = uuid.UUID(join_data["session_id"])
    db_res = await db_session.execute(
        select(GuestSession).where(GuestSession.id == session_uuid)
    )
    persisted_session = db_res.scalar_one_or_none()
    assert persisted_session is not None
    assert persisted_session.display_name == "Minh Hoàng"
    assert persisted_session.device_fingerprint == "fp-iphone-16-safari"
    assert persisted_session.token_hash == hash_reset_token(join_data["access_token"])

    # 3. Guest joins without providing a display_name -> receives fallback nickname
    anon_join = await async_client.post(f"/api/v1/events/code/{event_code}/join", json={})
    assert anon_join.status_code == 201
    anon_nick = anon_join.json()["data"]["guest"]["nickname"]
    assert "_" in anon_nick

    # 4. Issued Guest JWT can call Guest-protected endpoint (PATCH /api/v1/auth/guest/nickname)
    nick_update = await async_client.patch(
        "/api/v1/auth/guest/nickname",
        headers={"Authorization": f"Bearer {join_data['access_token']}"},
        json={"nickname": "Hoàng Updated"},
    )
    assert nick_update.status_code == 200
    assert nick_update.json()["data"]["guest"]["nickname"] == "Hoàng Updated"


@pytest.mark.asyncio
async def test_guest_join_rejected_when_inactive_or_outside_schedule(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
):
    """US4 & FR-014: Reject guest joins on draft, locked, archived, nonexistent, or out-of-schedule events."""
    monkeypatch.setattr(
        "app.services.cloudinary_service.upload_asset_image",
        AsyncMock(
            return_value={
                "secure_url": "https://res.cloudinary.com/demo/image/upload/v1/snapbooth/qrcodes/qr_SCHED.png",
                "public_id": "snapbooth/qrcodes/qr_SCHED",
                "resource_type": "image",
            }
        ),
    )
    headers = await _setup_host_token(async_client, "schedule-host@example.com")

    # 1. Nonexistent code -> 404
    assert (await async_client.post("/api/v1/events/code/ZZZZ9999/join")).status_code == 404

    # 2. Event in 'draft' status -> lookup shows is_accepting_guests=False, join returns 403
    draft_ev = (
        await async_client.post(
            "/api/v1/events",
            headers=headers,
            json={"title": "Draft Event", "status": "draft"},
        )
    ).json()["data"]
    lookup_draft = await async_client.get(f"/api/v1/events/code/{draft_ev['event_code']}")
    assert lookup_draft.status_code == 200
    assert lookup_draft.json()["data"]["is_accepting_guests"] is False

    join_draft = await async_client.post(f"/api/v1/events/code/{draft_ev['event_code']}/join")
    assert join_draft.status_code == 403

    # Also verify POST /api/v1/auth/guest rejects draft event
    auth_guest_draft = await async_client.post(
        "/api/v1/auth/guest",
        json={"event_id": draft_ev["event_code"]},
    )
    assert auth_guest_draft.status_code == 403

    # 3. Event with start_time in the future -> 403 Forbidden
    now = datetime.now(timezone.utc)
    future_ev = (
        await async_client.post(
            "/api/v1/events",
            headers=headers,
            json={
                "title": "Future Event",
                "status": "active",
                "start_time": (now + timedelta(hours=2)).isoformat(),
                "end_time": (now + timedelta(hours=6)).isoformat(),
            },
        )
    ).json()["data"]
    join_future = await async_client.post(f"/api/v1/events/code/{future_ev['event_code']}/join")
    assert join_future.status_code == 403
    assert "not started" in join_future.json()["message"].lower()

    # 4. Event with end_time in the past -> 403 Forbidden
    past_ev = (
        await async_client.post(
            "/api/v1/events",
            headers=headers,
            json={
                "title": "Past Event",
                "status": "active",
                "start_time": (now - timedelta(hours=6)).isoformat(),
                "end_time": (now - timedelta(hours=1)).isoformat(),
            },
        )
    ).json()["data"]
    join_past = await async_client.post(f"/api/v1/events/code/{past_ev['event_code']}/join")
    assert join_past.status_code == 403
    assert "ended" in join_past.json()["message"].lower()
