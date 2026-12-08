import uuid

import pytest
from httpx import AsyncClient

from app.models.photo import Photo


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_admin_moderation_invalidates_individual_and_prepared_zip_downloads(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
    download_runtime,
):
    principals = authorization_principals
    event = principals["event"]
    event_id = event.id
    photo = Photo(
        event_id=event_id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Download Guest",
        image_url="https://res.cloudinary.com/test-cloud/image/upload/photo.png",
        thumbnail_url="https://res.cloudinary.com/test-cloud/image/upload/thumb.png",
        layout_type="single",
        status="approved",
    )
    db_session.add(photo)
    await db_session.commit()
    photo_id = str(photo.id)

    accepted = await async_client.post(
        f"/api/v1/photos/event/{event_id}/downloads",
        headers=_auth(principals["host_token"]),
    )
    assert accepted.status_code == 202
    operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
    operation = download_runtime.operations[operation_id]
    assert operation.task_handle is not None
    await operation.task_handle

    moderated = await async_client.patch(
        f"/api/v1/admin/photos/{photo_id}/moderation",
        headers=_auth(principals["admin_token"]),
        json={"action": "hide"},
    )
    assert moderated.status_code == 200

    individual = await async_client.get(
        f"/api/v1/photos/{photo_id}/download",
        headers=_auth(principals["guest_token"]),
    )
    archive = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert individual.status_code == 404
    assert archive.status_code == 409
    assert not archive.content.startswith(b"PK")
    assert operation.state == "failed"
    assert operation.failure_code == "eligibility_changed"
