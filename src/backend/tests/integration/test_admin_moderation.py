import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_admin_hiding_photo_preserves_host_visibility_and_removes_guest_visibility(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    event_id = principals["event"].id
    guest_token = principals["guest_token"]
    host_token = principals["host_token"]
    admin_token = principals["admin_token"]
    photo = Photo(
        event_id=event_id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Visibility Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumbnail.jpg",
        layout_type="single",
        status="approved",
    )
    db_session.add(photo)
    await db_session.commit()
    photo_id = str(photo.id)

    before = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(guest_token),
    )
    assert before.status_code == 200
    assert [item["id"] for item in before.json()["data"]] == [photo_id]

    moderated = await async_client.patch(
        f"/api/v1/admin/photos/{photo_id}/moderation",
        headers=_auth(admin_token),
        json={"action": "hide"},
    )
    assert moderated.status_code == 200
    assert moderated.json()["data"]["status"] == "hidden"

    guest_after = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(guest_token),
    )
    host_after = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=_auth(host_token),
    )
    assert guest_after.status_code == 200
    assert guest_after.json()["data"] == []
    assert host_after.status_code == 200
    assert host_after.json()["data"][0]["id"] == photo_id
    assert host_after.json()["data"][0]["status"] == "hidden"
    assert "image_url" not in host_after.json()["data"][0]

    outbox_types = await db_session.scalars(
        select(PhotoEventOutbox.work_type).where(
            PhotoEventOutbox.photo_id == photo.id
        )
    )
    assert outbox_types.all() == ["photo_removed"]
