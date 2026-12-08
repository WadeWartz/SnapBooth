import uuid
import zipfile
from datetime import datetime, timezone
from io import BytesIO

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.photo import Photo


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _photo(
    event: Event,
    guest_session_id: uuid.UUID,
    *,
    photo_status: str = "approved",
    deleted_at: datetime | None = None,
) -> Photo:
    photo_id = uuid.uuid4()
    return Photo(
        id=photo_id,
        event_id=event.id,
        guest_session_id=guest_session_id,
        public_id=f"snapbooth/photos/{photo_id}",
        uploader_name="Archive Guest",
        image_url=(
            "https://res.cloudinary.com/test-cloud/image/upload/"
            f"v123/snapbooth/photos/{photo_id}.png"
        ),
        thumbnail_url=(
            "https://res.cloudinary.com/test-cloud/image/upload/"
            "c_fill,w_100/thumbnail.png"
        ),
        layout_type="single",
        status=photo_status,
        status_before_hidden="approved" if photo_status == "hidden" else None,
        deleted_at=deleted_at,
    )


async def _ready_operation(
    async_client: AsyncClient,
    event: Event,
    *,
    event_identifier: str,
    host_token: str,
    download_runtime,
) -> uuid.UUID:
    accepted = await async_client.post(
        f"/api/v1/photos/event/{event_identifier}/downloads",
        headers=_auth(host_token),
    )
    assert accepted.status_code == 202
    operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
    operation = download_runtime.operations[operation_id]
    assert operation.task_handle is not None
    await operation.task_handle
    return operation_id


@pytest.mark.asyncio
async def test_album_contains_only_approved_non_deleted_same_event_photos(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    image_bytes_factory,
):
    principals = authorization_principals
    event = principals["event"]
    event_identifier = event.event_code
    approved = _photo(event, principals["guest"].id)
    pending = _photo(event, principals["guest"].id, photo_status="pending")
    deleted = _photo(
        event,
        principals["guest"].id,
        deleted_at=datetime.now(timezone.utc),
    )
    other_event_photo = _photo(
        principals["other_event"],
        principals["other_guest"].id,
    )
    approved_id = approved.id
    db_session.add_all([approved, pending, deleted, other_event_photo])
    await db_session.commit()

    operation_id = await _ready_operation(
        async_client,
        event,
        event_identifier=event_identifier,
        host_token=principals["host_token"],
        download_runtime=download_runtime,
    )
    operation = download_runtime.operations[operation_id]
    assert operation.photo_ids == [approved_id]

    response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert response.status_code == 200
    with zipfile.ZipFile(BytesIO(response.content)) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [f"snapbooth_photo_{approved_id}.png"]
        assert archive.read(archive.namelist()[0]) == image_bytes_factory("PNG")


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["moderated", "deleted"])
async def test_photo_moderation_or_deletion_after_preparation_invalidates_archive(
    change: str,
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event_id = principals["event"].id
    photo = _photo(principals["event"], principals["guest"].id)
    db_session.add(photo)
    await db_session.commit()
    operation_id = await _ready_operation(
        async_client,
        principals["event"],
        event_identifier=str(event_id),
        host_token=principals["host_token"],
        download_runtime=download_runtime,
    )

    if change == "moderated":
        photo.status = "hidden"
    else:
        photo.deleted_at = datetime.now(timezone.utc)
    await db_session.commit()
    response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers=_auth(principals["host_token"]),
    )

    assert response.status_code == 409
    assert not response.content.startswith(b"PK")
    operation = download_runtime.operations[operation_id]
    assert operation.state == "failed"
    assert operation.failure_code == "eligibility_changed"
    assert operation.archive_buffer is None
    status_response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}",
        headers=_auth(principals["host_token"]),
    )
    assert status_response.status_code == 200
    assert status_response.json()["data"]["failure"]["code"] == (
        "eligibility_changed"
    )


@pytest.mark.asyncio
async def test_status_and_file_routes_revalidate_deleted_or_transferred_event(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event_id = principals["event"].id
    other_host_id = principals["other_host"].id
    deleted_photo = _photo(principals["event"], principals["guest"].id)
    transferred_photo = _photo(
        principals["event"],
        principals["guest"].id,
    )
    db_session.add_all([deleted_photo, transferred_photo])
    await db_session.commit()

    deleted_operation_id = await _ready_operation(
        async_client,
        principals["event"],
        event_identifier=str(event_id),
        host_token=principals["host_token"],
        download_runtime=download_runtime,
    )
    deleted_operation = download_runtime.operations[deleted_operation_id]
    principals["event"].deleted_at = datetime.now(timezone.utc)
    await db_session.commit()

    status_response = await async_client.get(
        f"/api/v1/photos/downloads/{deleted_operation_id}",
        headers=_auth(principals["host_token"]),
    )
    file_response = await async_client.get(
        f"/api/v1/photos/downloads/{deleted_operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert status_response.status_code == 404
    assert file_response.status_code == 404
    assert deleted_operation.archive_buffer is None
    assert deleted_operation.state == "failed"

    principals["event"].deleted_at = None
    await db_session.commit()
    transferred_operation_id = await _ready_operation(
        async_client,
        principals["event"],
        event_identifier=str(event_id),
        host_token=principals["host_token"],
        download_runtime=download_runtime,
    )
    principals["event"].host_id = other_host_id
    await db_session.commit()

    former_host_status = await async_client.get(
        f"/api/v1/photos/downloads/{transferred_operation_id}",
        headers=_auth(principals["host_token"]),
    )
    new_host_status = await async_client.get(
        f"/api/v1/photos/downloads/{transferred_operation_id}",
        headers=_auth(principals["other_host_token"]),
    )
    former_host_file = await async_client.get(
        f"/api/v1/photos/downloads/{transferred_operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert former_host_status.status_code == 404
    assert new_host_status.status_code == 404
    assert former_host_file.status_code == 404


@pytest.mark.asyncio
async def test_archive_range_resume_uses_same_immutable_bytes(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event_code = principals["event"].event_code
    db_session.add(_photo(principals["event"], principals["guest"].id))
    await db_session.commit()
    operation_id = await _ready_operation(
        async_client,
        principals["event"],
        event_identifier=event_code,
        host_token=principals["host_token"],
        download_runtime=download_runtime,
    )
    operation = download_runtime.operations[operation_id]
    assert operation.archive_buffer is not None
    expected_archive = operation.archive_buffer.getvalue()
    headers = _auth(principals["host_token"])

    first = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers={**headers, "Range": "bytes=0-9"},
    )
    assert first.status_code == 206
    assert first.headers["content-range"] == (
        f"bytes 0-9/{len(expected_archive)}"
    )

    second = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers={
            **headers,
            "Range": f"bytes=10-{len(expected_archive) - 1}",
            "If-Range": first.headers["etag"],
        },
    )
    assert second.status_code == 206
    assert first.content + second.content == expected_archive
    assert operation_id not in download_runtime.operations

    next_operation_id = await _ready_operation(
        async_client,
        principals["event"],
        event_identifier=event_code,
        host_token=principals["host_token"],
        download_runtime=download_runtime,
    )
    next_operation = download_runtime.operations[next_operation_id]
    assert next_operation.archive_buffer is not None
    expected_full_archive = next_operation.archive_buffer.getvalue()
    if_range_mismatch = await async_client.get(
        f"/api/v1/photos/downloads/{next_operation_id}/file",
        headers={
            **headers,
            "Range": "bytes=0-9",
            "If-Range": '"stale-etag"',
        },
    )
    assert if_range_mismatch.status_code == 200
    assert if_range_mismatch.content == expected_full_archive
