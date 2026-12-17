"""
Integration tests for Event Lifecycle State Transitions and Soft Deletion (US3).
"""

import uuid
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.photo_event_outbox import PhotoEventOutbox
from app.models.user import User


async def _create_host_and_event(client: AsyncClient, email: str = "lifecycle-host@example.com"):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Lifecycle Host",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    with patch(
        "app.services.event_service.upload_event_qr_code",
        new=AsyncMock(return_value="https://example.test/qr.png"),
    ):
        ev = await client.post(
            "/api/v1/events",
            headers=headers,
            json={"title": "Lifecycle Event"},
        )
    assert ev.status_code == 201, ev.text
    return headers, ev.json()["data"]


@pytest.mark.asyncio
async def test_event_status_lifecycle_transitions_and_archive_lock(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    """US3: Verify draft -> active -> locked -> active -> archived transitions and archive immutability for Hosts."""
    headers, event = await _create_host_and_event(async_client)
    event_id = event["id"]
    assert event["status"] == "draft"

    # 1. draft -> active
    r1 = await async_client.patch(
        f"/api/v1/events/{event_id}/status",
        headers=headers,
        json={"status": "active"},
    )
    assert r1.status_code == 200
    assert r1.json()["data"]["status"] == "active"

    # 2. active -> locked
    r2 = await async_client.patch(
        f"/api/v1/events/{event_id}/status",
        headers=headers,
        json={"status": "locked"},
    )
    assert r2.status_code == 200
    assert r2.json()["data"]["status"] == "locked"

    # 3. locked -> active (reopen)
    r3 = await async_client.patch(
        f"/api/v1/events/{event_id}/status",
        headers=headers,
        json={"status": "active"},
    )
    assert r3.status_code == 200
    assert r3.json()["data"]["status"] == "active"

    # 4. active -> archived
    r4 = await async_client.patch(
        f"/api/v1/events/{event_id}/status",
        headers=headers,
        json={"status": "archived"},
    )
    assert r4.status_code == 200
    assert r4.json()["data"]["status"] == "archived"

    # 5. Standard Host cannot reopen or edit an archived event -> 400 Bad Request
    reopen_resp = await async_client.patch(
        f"/api/v1/events/{event_id}/status",
        headers=headers,
        json={"status": "active"},
    )
    assert reopen_resp.status_code == 400

    edit_archived = await async_client.patch(
        f"/api/v1/events/{event_id}",
        headers=headers,
        json={"title": "Cannot Edit Archived"},
    )
    assert edit_archived.status_code == 400

    # 6. Admin can unlock an archived event back to active
    admin = User(
        email="admin-lifecycle@example.com",
        hashed_password=hash_password("AdminPass!123"),
        full_name="Lifecycle Admin",
        role="admin",
        oauth_provider="local",
        is_active=True,
    )
    db_session.add(admin)
    await db_session.flush()
    admin_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "admin-lifecycle@example.com", "password": "AdminPass!123"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['data']['access_token']}"}

    admin_reopen = await async_client.patch(
        f"/api/v1/events/{event_id}/status",
        headers=admin_headers,
        json={"status": "active"},
    )
    assert admin_reopen.status_code == 200
    assert admin_reopen.json()["data"]["status"] == "active"


@pytest.mark.asyncio
async def test_soft_delete_event_hides_from_all_queries(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    """US3: Verify soft-deleting an event hides it from Host listings, detail view, and public lookup."""
    headers, event = await _create_host_and_event(async_client, "softdelete-host@example.com")
    event_id = event["id"]
    event_code = event["event_code"]

    # Delete event
    del_resp = await async_client.delete(f"/api/v1/events/{event_id}", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["data"]["deleted"] is True
    invalidation = await db_session.scalar(
        select(PhotoEventOutbox).where(
            PhotoEventOutbox.event_id == uuid.UUID(event_id),
            PhotoEventOutbox.work_type == "event_unavailable",
        )
    )
    assert invalidation is not None
    assert invalidation.delivered_at is None

    # Excluded from Host listing
    list_resp = await async_client.get("/api/v1/events", headers=headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["data"]["total"] == 0

    # 404 on detail, update, second delete, and public lookup
    assert (await async_client.get(f"/api/v1/events/{event_id}", headers=headers)).status_code == 404
    assert (await async_client.delete(f"/api/v1/events/{event_id}", headers=headers)).status_code == 404
    assert (await async_client.get(f"/api/v1/events/code/{event_code}")).status_code == 404
