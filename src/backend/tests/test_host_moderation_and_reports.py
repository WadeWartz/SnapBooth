"""Tests for guest photo violation reporting and host event photo moderation APIs."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.moderation import Report
from app.models.photo import Photo


async def _create_photo(
    db_session: AsyncSession,
    *,
    event_id: uuid.UUID,
    guest_session_id: uuid.UUID | None = None,
    status: str = "pending",
    uploader_name: str = "Guest One",
) -> Photo:
    photo = Photo(
        event_id=event_id,
        guest_session_id=guest_session_id,
        public_id=f"snapbooth/test/{uuid.uuid4().hex}",
        uploader_name=uploader_name,
        image_url="https://example.test/photo.jpg",
        thumbnail_url="https://example.test/thumb.jpg",
        layout_type="1x4",
        status=status,
        status_before_hidden="approved" if status == "hidden" else None,
    )
    db_session.add(photo)
    await db_session.flush()
    return photo


@pytest.mark.asyncio
async def test_guest_can_report_photo_in_same_event(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    event = authorization_principals["event"]
    guest = authorization_principals["guest"]
    guest_token = authorization_principals["guest_token"]
    other_guest_token = authorization_principals["other_guest_token"]

    photo = await _create_photo(
        db_session,
        event_id=event.id,
        guest_session_id=guest.id,
        status="approved",
    )
    photo_id = photo.id
    await db_session.commit()

    # Cross-event guest is forbidden
    forbidden_res = await async_client.post(
        f"/api/v1/photos/{photo_id}/reports",
        json={"reason": "Inappropriate content"},
        headers={"Authorization": f"Bearer {other_guest_token}"},
    )
    assert forbidden_res.status_code == 403

    # Short/blank reason fails validation
    invalid_res = await async_client.post(
        f"/api/v1/photos/{photo_id}/reports",
        json={"reason": "  "},
        headers={"Authorization": f"Bearer {guest_token}"},
    )
    assert invalid_res.status_code == 422

    # Valid report succeeds
    res = await async_client.post(
        f"/api/v1/photos/{photo_id}/reports",
        json={"reason": "Inappropriate content"},
        headers={"Authorization": f"Bearer {guest_token}"},
    )
    assert res.status_code == 201
    body = res.json()["data"]
    assert body["photo_id"] == str(photo_id)
    assert body["reporter_name"] == "Guest One"
    assert body["reason"] == "Inappropriate content"
    assert body["status"] == "pending"

    saved = (
        await db_session.execute(select(Report).where(Report.photo_id == photo_id))
    ).scalar_one()
    assert saved.reason == "Inappropriate content"

    # Unknown photo returns 404
    missing_res = await async_client.post(
        f"/api/v1/photos/{uuid.uuid4()}/reports",
        json={"reason": "Does not exist"},
        headers={"Authorization": f"Bearer {guest_token}"},
    )
    assert missing_res.status_code == 404


@pytest.mark.asyncio
async def test_host_event_moderation_list_and_status_transitions(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    event_id = authorization_principals["event"].id
    other_event_id = authorization_principals["other_event"].id
    host_token = authorization_principals["host_token"]
    other_host_token = authorization_principals["other_host_token"]
    admin_token = authorization_principals["admin_token"]

    pending_photo = await _create_photo(db_session, event_id=event_id, status="pending")
    approved_photo = await _create_photo(db_session, event_id=event_id, status="approved")
    other_photo = await _create_photo(db_session, event_id=other_event_id, status="pending")
    pending_photo_id = pending_photo.id
    approved_photo_id = approved_photo.id
    other_photo_id = other_photo.id
    await db_session.commit()

    # Unrelated host cannot list or moderate
    forbidden_list = await async_client.get(
        f"/api/v1/events/{event_id}/moderation/photos",
        headers={"Authorization": f"Bearer {other_host_token}"},
    )
    assert forbidden_list.status_code == 403

    forbidden_patch = await async_client.patch(
        f"/api/v1/events/{event_id}/moderation/photos/{pending_photo_id}",
        json={"status": "approved"},
        headers={"Authorization": f"Bearer {other_host_token}"},
    )
    assert forbidden_patch.status_code == 403

    # Owning host lists all and filtered photos
    list_all = await async_client.get(
        f"/api/v1/events/{event_id}/moderation/photos",
        headers={"Authorization": f"Bearer {host_token}"},
    )
    assert list_all.status_code == 200
    assert {item["id"] for item in list_all.json()["data"]} == {
        str(pending_photo_id),
        str(approved_photo_id),
    }

    list_pending = await async_client.get(
        f"/api/v1/events/{event_id}/moderation/photos",
        params={"status": "pending"},
        headers={"Authorization": f"Bearer {host_token}"},
    )
    assert list_pending.status_code == 200
    assert [item["id"] for item in list_pending.json()["data"]] == [str(pending_photo_id)]

    # Admin can also access list
    admin_list = await async_client.get(
        f"/api/v1/events/{event_id}/moderation/photos",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_list.status_code == 200
    assert len(admin_list.json()["data"]) == 2

    # Photo from another event returns 404
    wrong_event_patch = await async_client.patch(
        f"/api/v1/events/{event_id}/moderation/photos/{other_photo_id}",
        json={"status": "approved"},
        headers={"Authorization": f"Bearer {host_token}"},
    )
    assert wrong_event_patch.status_code == 404

    # Transitions: pending -> approved -> hidden -> approved -> rejected
    for target_status in ("approved", "hidden", "approved", "rejected"):
        patch_res = await async_client.patch(
            f"/api/v1/events/{event_id}/moderation/photos/{pending_photo_id}",
            json={"status": target_status},
            headers={"Authorization": f"Bearer {host_token}"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["data"] == {
            "id": str(pending_photo_id),
            "status": target_status,
        }
