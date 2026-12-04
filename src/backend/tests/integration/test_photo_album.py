"""Authorization, visibility, pagination, and delete contracts for Event albums."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox


def _photo(
    event: Event,
    guest_session_id: uuid.UUID,
    *,
    photo_id: uuid.UUID | None = None,
    photo_status: str = "approved",
    created_at: datetime | None = None,
    deleted_at: datetime | None = None,
) -> Photo:
    return Photo(
        id=photo_id or uuid.uuid4(),
        event_id=event.id,
        guest_session_id=guest_session_id,
        public_id=f"snapbooth/photos/{uuid.uuid4().hex}",
        uploader_name="Album Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumbnail.jpg",
        layout_type="single",
        status=photo_status,
        status_before_hidden="approved" if photo_status == "hidden" else None,
        content_sha256=uuid.uuid4().hex + uuid.uuid4().hex[:32],
        created_at=created_at or datetime.now(timezone.utc),
        deleted_at=deleted_at,
    )


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_guest_and_host_album_visibility_is_event_scoped(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    principals = authorization_principals
    event = principals["event"]
    guest = principals["guest"]
    approved = _photo(event, guest.id)
    pending = _photo(event, guest.id, photo_status="pending")
    rejected = _photo(event, guest.id, photo_status="rejected")
    hidden = _photo(event, guest.id, photo_status="hidden")
    deleted = _photo(
        event,
        guest.id,
        deleted_at=datetime.now(timezone.utc),
    )
    event_id = str(event.id)
    approved_id = str(approved.id)
    deleted_id = str(deleted.id)
    approved_url = approved.image_url
    db_session.add_all([approved, pending, rejected, hidden, deleted])
    await db_session.commit()

    guest_response = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["guest_token"]),
    )
    assert guest_response.status_code == 200
    guest_items = guest_response.json()["data"]
    assert [item["id"] for item in guest_items] == [approved_id]
    assert guest_items[0]["image_url"] == approved_url

    for event_status in ("locked", "archived"):
        event.status = event_status
        await db_session.commit()
        lifecycle_response = await async_client.get(
            f"/api/v1/photos/event/{event_id}",
            headers=_auth(principals["guest_token"]),
        )
        assert lifecycle_response.status_code == 200
    event.status = "active"
    await db_session.commit()

    host_response = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["host_token"]),
    )
    assert host_response.status_code == 200
    host_items = host_response.json()["data"]
    assert {item["status"] for item in host_items} == {
        "approved",
        "pending",
        "rejected",
        "hidden",
    }
    assert deleted_id not in {item["id"] for item in host_items}
    for item in host_items:
        if item["status"] != "approved":
            assert "image_url" not in item
            assert "thumbnail_url" not in item
            assert "public_id" not in item

    cross_event = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["other_guest_token"]),
    )
    wrong_host = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["other_host_token"]),
    )
    admin_read = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["admin_token"]),
    )
    for denied in (cross_event, wrong_host, admin_read):
        assert denied.status_code == 403
        assert approved_id not in denied.text
        assert approved_url not in denied.text


@pytest.mark.asyncio
async def test_guest_album_available_outside_schedule_but_not_for_draft_or_deleted_event(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    principals = authorization_principals
    event = principals["event"]
    photo = _photo(event, principals["guest"].id)
    event.start_time = datetime.now(timezone.utc) + timedelta(days=1)
    event.end_time = datetime.now(timezone.utc) - timedelta(days=1)
    event_id = str(event.id)
    photo_id = str(photo.id)
    db_session.add(photo)
    await db_session.commit()

    response = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["guest_token"]),
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [photo_id]

    event.status = "draft"
    await db_session.commit()
    draft = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["guest_token"]),
    )
    assert draft.status_code == 403

    event.status = "active"
    event.deleted_at = datetime.now(timezone.utc)
    await db_session.commit()
    deleted_event = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(principals["host_token"]),
    )
    assert deleted_event.status_code == 404


@pytest.mark.asyncio
async def test_album_pagination_headers_bounds_and_legacy_array(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    principals = authorization_principals
    event = principals["event"]
    created_at = datetime(2026, 12, 4, tzinfo=timezone.utc)
    photos = [
        _photo(
            event,
            principals["guest"].id,
            photo_id=uuid.UUID(hex=f"a{index:031x}"),
            created_at=created_at,
        )
        for index in (1, 2, 3)
    ]
    photo_ids = [str(photo.id) for photo in photos]
    event_code = event.event_code
    db_session.add_all(photos)
    await db_session.commit()

    url = f"/api/v1/photos/event/{event_code}"
    legacy = await async_client.get(url, headers=_auth(principals["host_token"]))
    assert legacy.status_code == 200
    assert isinstance(legacy.json()["data"], list)
    assert len(legacy.json()["data"]) == 3

    page_one = await async_client.get(
        url,
        params={"page": 1, "size": 2},
        headers={**_auth(principals["host_token"]), "Origin": "http://localhost:5173"},
    )
    assert page_one.status_code == 200
    assert page_one.headers["x-page"] == "1"
    assert page_one.headers["x-page-size"] == "2"
    assert page_one.headers["x-total-count"] == "3"
    assert "x-page" in page_one.headers["access-control-expose-headers"].lower()
    assert [item["id"] for item in page_one.json()["data"]] == photo_ids[2:0:-1]

    empty_page = await async_client.get(
        url,
        params={"page": 5, "size": 2},
        headers=_auth(principals["host_token"]),
    )
    assert empty_page.json()["data"] == []
    assert empty_page.headers["x-total-count"] == "3"
    assert (await async_client.get(url, params={"page": 1}, headers=_auth(principals["host_token"]))).status_code == 422
    assert (
        await async_client.get(
            url,
            params={"page": 1, "size": 101},
            headers=_auth(principals["host_token"]),
        )
    ).status_code == 422


@pytest.mark.asyncio
async def test_photo_delete_authorization_is_idempotent_and_enqueues_work(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    principals = authorization_principals
    event = principals["event"]
    photo = _photo(event, principals["guest"].id)
    admin_photo = _photo(
        principals["other_event"],
        principals["other_guest"].id,
    )
    db_session.add_all([photo, admin_photo])
    photo_id = photo.id
    photo_url = photo.image_url
    admin_photo_id = admin_photo.id
    await db_session.commit()

    guest_denied = await async_client.delete(
        f"/api/v1/photos/{photo_id}",
        headers=_auth(principals["guest_token"]),
    )
    other_host_denied = await async_client.delete(
        f"/api/v1/photos/{photo_id}",
        headers=_auth(principals["other_host_token"]),
    )
    assert guest_denied.status_code == 403
    assert other_host_denied.status_code == 403

    deleted = await async_client.delete(
        f"/api/v1/photos/{photo_id}",
        headers=_auth(principals["host_token"]),
    )
    assert deleted.status_code == 202
    assert photo_url not in deleted.text
    assert deleted.json()["data"]["deleted"] is True
    assert deleted.json()["data"]["cleanup_state"] == "accepted"

    repeated = await async_client.delete(
        f"/api/v1/photos/{photo_id}",
        headers=_auth(principals["host_token"]),
    )
    assert repeated.status_code == 202
    assert repeated.json()["data"]["deleted"] is True
    assert await db_session.scalar(
        select(func.count()).select_from(PhotoEventOutbox).where(
            PhotoEventOutbox.photo_id == photo_id,
            PhotoEventOutbox.work_type == "delete_cloudinary_media",
        )
    ) == 1
    assert await db_session.scalar(
        select(func.count()).select_from(PhotoEventOutbox).where(
            PhotoEventOutbox.photo_id == photo_id,
            PhotoEventOutbox.work_type == "photo_removed",
        )
    ) == 1

    admin_delete = await async_client.delete(
        f"/api/v1/photos/{admin_photo_id}",
        headers=_auth(principals["admin_token"]),
    )
    assert admin_delete.status_code == 202
    missing = await async_client.delete(
        f"/api/v1/photos/{uuid.uuid4()}",
        headers=_auth(principals["host_token"]),
    )
    assert missing.status_code == 404
