import asyncio
import uuid
import zipfile
from dataclasses import replace
from io import BytesIO

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import fastapi_app
from app.models.event import Event
from app.models.photo import Photo
from app.services.download_service import DownloadManager


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _photo(
    event: Event,
    guest_session_id: uuid.UUID,
    *,
    photo_status: str = "approved",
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
        thumbnail_url="https://res.cloudinary.com/test-cloud/image/upload/"
        "c_fill,w_100/thumbnail.png",
        layout_type="single",
        status=photo_status,
        status_before_hidden="approved" if photo_status == "hidden" else None,
        deleted_at=None,
    )


@pytest.mark.asyncio
async def test_album_create_status_and_file_contract(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    image_bytes_factory,
):
    principals = authorization_principals
    event = principals["event"]
    event_code = event.event_code
    photo = _photo(event, principals["guest"].id)
    photo_id = photo.id
    db_session.add(photo)
    await db_session.commit()

    created = await async_client.post(
        f"/api/v1/photos/event/{event_code}/downloads",
        headers=_auth(principals["host_token"]),
    )
    assert created.status_code == 202
    created_data = created.json()["data"]
    assert created_data["state"] in {"queued", "preparing", "ready"}
    assert created_data["state_transitions"][0]["state"] == "queued"
    assert created_data["failure"] is None

    operation_id = uuid.UUID(created_data["operation_id"])
    operation = download_runtime.operations[operation_id]
    assert operation.task_handle is not None
    await operation.task_handle

    status_response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}",
        headers=_auth(principals["host_token"]),
    )
    assert status_response.status_code == 200
    status_data = status_response.json()["data"]
    assert status_data["state"] == "ready"
    assert status_data["download_url"].endswith(
        f"/downloads/{operation_id}/file"
    )

    file_response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert file_response.status_code == 200
    assert file_response.headers["content-type"] == "application/zip"
    assert file_response.headers["cache-control"] == "private, no-store"
    assert file_response.headers["x-content-type-options"] == "nosniff"
    with zipfile.ZipFile(BytesIO(file_response.content)) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [f"snapbooth_photo_{photo_id}.png"]
        assert archive.read(archive.namelist()[0]) == image_bytes_factory("PNG")

    expired = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}",
        headers=_auth(principals["host_token"]),
    )
    assert expired.status_code == 404
    unavailable_file = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert unavailable_file.status_code == 404


@pytest.mark.asyncio
async def test_album_creation_denies_guest_admin_and_non_owner(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    photo = _photo(principals["event"], principals["guest"].id)
    photo_url = photo.image_url
    db_session.add(photo)
    await db_session.commit()
    url = f"/api/v1/photos/event/{principals['event'].id}/downloads"

    responses = [
        await async_client.post(url, headers=_auth(principals["guest_token"])),
        await async_client.post(url, headers=_auth(principals["admin_token"])),
        await async_client.post(
            url,
            headers=_auth(principals["other_host_token"]),
        ),
        await async_client.post(url),
    ]

    assert [response.status_code for response in responses] == [
        403,
        403,
        403,
        401,
    ]
    assert all(photo_url not in response.text for response in responses)


@pytest.mark.asyncio
async def test_empty_album_returns_sanitized_conflict(
    async_client: AsyncClient,
    authorization_principals: dict,
    download_runtime,
):
    event = authorization_principals["event"]
    response = await async_client.post(
        f"/api/v1/photos/event/{event.id}/downloads",
        headers=_auth(authorization_principals["host_token"]),
    )

    assert response.status_code == 409
    assert response.json()["success"] is False
    assert "eligible photos" in response.json()["message"]


@pytest.mark.asyncio
async def test_unconfigured_admission_uses_standard_sanitized_error(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    principals = authorization_principals
    db_session.add(_photo(principals["event"], principals["guest"].id))
    await db_session.commit()

    response = await async_client.post(
        f"/api/v1/photos/event/{principals['event'].id}/downloads",
        headers=_auth(principals["host_token"]),
    )

    assert response.status_code == 503
    assert response.json()["success"] is False
    assert "capacity" in response.json()["message"].lower()


@pytest.mark.asyncio
async def test_exhausted_operation_admission_returns_preacceptance_503(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    media_transport_factory,
):
    principals = authorization_principals
    event_id = principals["event"].id
    event_code = principals["event"].event_code
    db_session.add(_photo(principals["event"], principals["guest"].id))
    await db_session.commit()

    media_client = httpx.AsyncClient(
        transport=media_transport_factory(delay_seconds=0.5),
        timeout=None,
    )
    manager = DownloadManager(
        replace(
            download_runtime.limits,
            max_queued_operations=1,
            max_preparing_operations=1,
        ),
        cloud_name=download_runtime.cloud_name,
        media_client=media_client,
    )
    await manager.start()
    previous_manager = fastapi_app.state.download_manager
    fastapi_app.state.download_manager = manager
    url = f"/api/v1/photos/event/{event_code}/downloads"
    try:
        first = await async_client.post(
            url,
            headers=_auth(principals["host_token"]),
        )
        assert first.status_code == 202
        await asyncio.sleep(0)
        second = await async_client.post(
            f"/api/v1/photos/event/{event_id}/downloads",
            headers=_auth(principals["host_token"]),
        )
        assert second.status_code == 202
        await asyncio.sleep(0)

        rejected = await async_client.post(
            url,
            headers=_auth(principals["host_token"]),
        )
        assert rejected.status_code == 503
        assert rejected.json()["success"] is False
        assert "temporarily unavailable" in rejected.json()["message"]
        assert "failure_code" not in rejected.text
        assert "failure_message" not in rejected.text
    finally:
        fastapi_app.state.download_manager = previous_manager
        await manager.shutdown()
        await media_client.aclose()


@pytest.mark.asyncio
async def test_async_failure_has_nested_sanitized_shape_and_failed_file_conflict(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    media_transport_factory,
):
    principals = authorization_principals
    photo = _photo(principals["event"], principals["guest"].id)
    photo_url = photo.image_url
    db_session.add(photo)
    await db_session.commit()

    old_client = download_runtime.media_client
    failing_client = httpx.AsyncClient(
        transport=media_transport_factory(status_code=404, body=b""),
        timeout=None,
    )
    download_runtime.media_client = failing_client
    try:
        accepted = await async_client.post(
            f"/api/v1/photos/event/{principals['event'].id}/downloads",
            headers=_auth(principals["host_token"]),
        )
        assert accepted.status_code == 202
        operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
        operation = download_runtime.operations[operation_id]
        await operation.task_handle

        status_response = await async_client.get(
            f"/api/v1/photos/downloads/{operation_id}",
            headers=_auth(principals["host_token"]),
        )
        assert status_response.status_code == 200
        failure = status_response.json()["data"]["failure"]
        assert set(failure) == {"code", "message"}
        assert "failure_code" not in status_response.json()["data"]
        assert "failure_message" not in status_response.json()["data"]
        assert operation.processed_photos == 1
        assert operation.skipped_photos == 1

        file_response = await async_client.get(
            f"/api/v1/photos/downloads/{operation_id}/file",
            headers=_auth(principals["host_token"]),
        )
        assert file_response.status_code == 409
        assert photo_url not in file_response.text
    finally:
        download_runtime.media_client = old_client
        await failing_client.aclose()


@pytest.mark.asyncio
async def test_accepted_capacity_failure_is_reported_without_source_details(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    media_transport_factory,
):
    principals = authorization_principals
    photo = _photo(principals["event"], principals["guest"].id)
    photo_url = photo.image_url
    db_session.add(photo)
    await db_session.commit()

    old_client = download_runtime.media_client
    oversized_client = httpx.AsyncClient(
        transport=media_transport_factory(
            declared_length=2 * 1024 * 1024,
        ),
        timeout=None,
    )
    download_runtime.media_client = oversized_client
    try:
        accepted = await async_client.post(
            f"/api/v1/photos/event/{principals['event'].id}/downloads",
            headers=_auth(principals["host_token"]),
        )
        assert accepted.status_code == 202
        operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
        operation = download_runtime.operations[operation_id]
        await operation.task_handle

        status_response = await async_client.get(
            f"/api/v1/photos/downloads/{operation_id}",
            headers=_auth(principals["host_token"]),
        )
        status_data = status_response.json()["data"]
        assert status_response.status_code == 200
        assert status_data["state"] == "failed"
        assert status_data["failure"]["code"] == "capacity_exceeded"
        assert photo_url not in status_response.text
        assert "MediaCapacityError" not in status_response.text

        file_response = await async_client.get(
            f"/api/v1/photos/downloads/{operation_id}/file",
            headers=_auth(principals["host_token"]),
        )
        assert file_response.status_code == 409
    finally:
        download_runtime.media_client = old_client
        await oversized_client.aclose()


@pytest.mark.asyncio
async def test_operation_status_is_host_only_and_current_event_scoped(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    db_session.add(_photo(principals["event"], principals["guest"].id))
    await db_session.commit()

    accepted = await async_client.post(
        f"/api/v1/photos/event/{principals['event'].id}/downloads",
        headers=_auth(principals["host_token"]),
    )
    operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
    operation = download_runtime.operations[operation_id]
    await operation.task_handle
    url = f"/api/v1/photos/downloads/{operation_id}"

    responses = [
        await async_client.get(url, headers=_auth(principals["guest_token"])),
        await async_client.get(url, headers=_auth(principals["admin_token"])),
        await async_client.get(
            url,
            headers=_auth(principals["other_host_token"]),
        ),
    ]
    assert [response.status_code for response in responses] == [403, 403, 404]

    file_responses = [
        await async_client.get(
            f"{url}/file",
            headers=_auth(principals["guest_token"]),
        ),
        await async_client.get(
            f"{url}/file",
            headers=_auth(principals["admin_token"]),
        ),
        await async_client.get(
            f"{url}/file",
            headers=_auth(principals["other_host_token"]),
        ),
    ]
    assert [response.status_code for response in file_responses] == [
        403,
        403,
        404,
    ]
