import asyncio
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from io import BytesIO

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import create_app, fastapi_app
from app.models.photo import Photo
from app.services.download_service import DownloadManager, DownloadOperationNotFound


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _approved_photo(event_id, guest_session_id) -> Photo:
    photo_id = uuid.uuid4()
    return Photo(
        id=photo_id,
        event_id=event_id,
        guest_session_id=guest_session_id,
        public_id=f"snapbooth/photos/{photo_id}",
        uploader_name="Lifecycle Guest",
        image_url=(
            "https://res.cloudinary.com/test-cloud/image/upload/"
            f"v123/snapbooth/photos/{photo_id}.png"
        ),
        thumbnail_url=(
            "https://res.cloudinary.com/test-cloud/image/upload/"
            "c_fill,w_100/thumbnail.png"
        ),
        layout_type="single",
        status="approved",
        deleted_at=None,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("photo_count", [500, 501])
async def test_lifecycle_counts_500_and_501_eligible_photos(
    photo_count: int,
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event_id = principals["event"].id
    event_code = principals["event"].event_code
    db_session.add_all(
        [
            _approved_photo(event_id, principals["guest"].id)
            for _ in range(photo_count)
        ]
    )
    await db_session.commit()

    eligible_count = await db_session.scalar(
        select(func.count()).select_from(Photo).where(
            Photo.event_id == event_id,
            Photo.status == "approved",
            Photo.deleted_at.is_(None),
        )
    )
    assert eligible_count == photo_count

    accepted = await async_client.post(
        f"/api/v1/photos/event/{event_code}/downloads",
        headers=_auth(principals["host_token"]),
    )
    assert accepted.status_code == 202
    accepted_data = accepted.json()["data"]
    assert accepted_data["state"] == "queued"
    operation_id = uuid.UUID(accepted_data["operation_id"])
    operation = download_runtime.operations[operation_id]
    assert operation.total_photos == photo_count
    assert operation.task_handle is not None
    await operation.task_handle

    status_response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}",
        headers=_auth(principals["host_token"]),
    )
    assert status_response.status_code == 200
    status_data = status_response.json()["data"]
    assert status_data["state"] == "ready"
    assert status_data["processed_photos"] == photo_count
    assert status_data["skipped_photos"] == 0
    assert [item["state"] for item in status_data["state_transitions"]] == [
        "queued",
        "preparing",
        "ready",
    ]

    file_response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert file_response.status_code == 200
    with zipfile.ZipFile(BytesIO(file_response.content)) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == photo_count


@pytest.mark.asyncio
async def test_expired_unknown_and_restarted_operations_are_not_found(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event_code = principals["event"].event_code
    db_session.add(_approved_photo(principals["event"].id, principals["guest"].id))
    await db_session.commit()
    accepted = await async_client.post(
        f"/api/v1/photos/event/{event_code}/downloads",
        headers=_auth(principals["host_token"]),
    )
    operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
    operation = download_runtime.operations[operation_id]
    await operation.task_handle

    unknown = await async_client.get(
        f"/api/v1/photos/downloads/{uuid.uuid4()}",
        headers=_auth(principals["host_token"]),
    )
    assert unknown.status_code == 404

    replacement = DownloadManager(
        download_runtime.limits,
        cloud_name=download_runtime.cloud_name,
        media_client=download_runtime.media_client,
    )
    await replacement.start()
    previous_manager = fastapi_app.state.download_manager
    fastapi_app.state.download_manager = replacement
    try:
        restarted = await async_client.get(
            f"/api/v1/photos/downloads/{operation_id}",
            headers=_auth(principals["host_token"]),
        )
        assert restarted.status_code == 404
    finally:
        fastapi_app.state.download_manager = previous_manager
        await replacement.shutdown()

    operation.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    expired = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}",
        headers=_auth(principals["host_token"]),
    )
    assert expired.status_code == 404
    assert operation_id not in download_runtime.operations
    assert operation.archive_buffer is None


@pytest.mark.asyncio
async def test_status_and_range_requests_can_overlap(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event_code = principals["event"].event_code
    db_session.add(_approved_photo(principals["event"].id, principals["guest"].id))
    await db_session.commit()
    accepted = await async_client.post(
        f"/api/v1/photos/event/{event_code}/downloads",
        headers=_auth(principals["host_token"]),
    )
    operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
    operation = download_runtime.operations[operation_id]
    await operation.task_handle
    assert operation.archive_size > 1

    status_response, range_response = await asyncio.gather(
        async_client.get(
            f"/api/v1/photos/downloads/{operation_id}",
            headers=_auth(principals["host_token"]),
        ),
        async_client.get(
            f"/api/v1/photos/downloads/{operation_id}/file",
            headers={
                **_auth(principals["host_token"]),
                "Range": "bytes=0-0",
            },
        ),
    )

    assert status_response.status_code == 200
    assert status_response.json()["data"]["state"] == "ready"
    assert range_response.status_code == 206
    assert len(range_response.content) == 1
    assert operation_id in download_runtime.operations
    assert download_runtime._active_transfers == 0

    next_accepted = await async_client.post(
        f"/api/v1/photos/event/{principals['event'].id}/downloads",
        headers=_auth(principals["host_token"]),
    )
    next_operation_id = uuid.UUID(next_accepted.json()["data"]["operation_id"])
    next_operation = download_runtime.operations[next_operation_id]
    assert next_operation.task_handle is not None
    await next_operation.task_handle
    assert next_operation.archive_buffer is not None
    expected_archive = next_operation.archive_buffer.getvalue()
    full_file = await async_client.get(
        f"/api/v1/photos/downloads/{next_operation_id}/file",
        headers=_auth(principals["host_token"]),
    )
    assert full_file.status_code == 200
    assert full_file.content == expected_archive
    assert next_operation_id not in download_runtime.operations


@pytest.mark.asyncio
async def test_operation_lookup_does_not_expose_another_hosts_operation(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    other_host_id = principals["other_host"].id
    db_session.add(_approved_photo(principals["event"].id, principals["guest"].id))
    await db_session.commit()
    accepted = await async_client.post(
        f"/api/v1/photos/event/{principals['event'].id}/downloads",
        headers=_auth(principals["host_token"]),
    )
    operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
    operation = download_runtime.operations[operation_id]
    await operation.task_handle

    response = await async_client.get(
        f"/api/v1/photos/downloads/{operation_id}",
        headers=_auth(principals["other_host_token"]),
    )
    assert response.status_code == 404
    with pytest.raises(DownloadOperationNotFound):
        await download_runtime.get_operation_for_owner(
            operation_id,
            other_host_id,
        )


@pytest.mark.asyncio
async def test_host_observes_preparing_before_ready(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    media_transport_factory,
):
    principals = authorization_principals
    event_code = principals["event"].event_code
    db_session.add(_approved_photo(principals["event"].id, principals["guest"].id))
    await db_session.commit()

    media_client = httpx.AsyncClient(
        transport=media_transport_factory(delay_seconds=0.25),
        timeout=None,
    )
    manager = DownloadManager(
        download_runtime.limits,
        cloud_name=download_runtime.cloud_name,
        media_client=media_client,
    )
    await manager.start()
    previous_manager = fastapi_app.state.download_manager
    fastapi_app.state.download_manager = manager
    try:
        accepted = await async_client.post(
            f"/api/v1/photos/event/{event_code}/downloads",
            headers=_auth(principals["host_token"]),
        )
        assert accepted.status_code == 202
        operation_id = uuid.UUID(accepted.json()["data"]["operation_id"])
        await asyncio.sleep(0)

        preparing = await async_client.get(
            f"/api/v1/photos/downloads/{operation_id}",
            headers=_auth(principals["host_token"]),
        )
        assert preparing.status_code == 200
        preparing_data = preparing.json()["data"]
        assert preparing_data["state"] == "preparing"
        assert [item["state"] for item in preparing_data["state_transitions"]] == [
            "queued",
            "preparing",
        ]

        operation = manager.operations[operation_id]
        assert operation.task_handle is not None
        await operation.task_handle
        ready = await async_client.get(
            f"/api/v1/photos/downloads/{operation_id}",
            headers=_auth(principals["host_token"]),
        )
        assert ready.status_code == 200
        assert ready.json()["data"]["state"] == "ready"
    finally:
        fastapi_app.state.download_manager = previous_manager
        await manager.shutdown()
        await media_client.aclose()


@pytest.mark.asyncio
async def test_application_lifespan_owns_and_closes_download_client(
    monkeypatch: pytest.MonkeyPatch,
):
    async def hold_outbox_worker(*args, **kwargs) -> None:
        await asyncio.Event().wait()

    monkeypatch.setattr("app.main.run_outbox_worker", hold_outbox_worker)
    application = create_app()

    async with application.router.lifespan_context(application):
        manager = application.state.download_manager
        media_client = application.state.download_http_client
        assert manager.media_client is media_client
        assert manager._started is True
        assert media_client.is_closed is False

    assert manager._closed is True
    assert media_client.is_closed is True
