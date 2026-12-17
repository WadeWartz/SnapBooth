import asyncio
import uuid
import zipfile
from dataclasses import replace

import httpx
import pytest

from app.services.download_service import (
    DownloadAdmissionUnavailable,
    DownloadLimits,
    DownloadManager,
    DownloadOperationNotFound,
    DownloadPhotoSource,
    InvalidByteRange,
    parse_byte_range,
    photo_filename,
)


def _limits() -> DownloadLimits:
    return DownloadLimits(
        max_queued_operations=2,
        max_preparing_operations=2,
        max_ready_archives=4,
        max_active_transfers=2,
        max_media_transfers=2,
        max_source_bytes=1024 * 1024,
        max_archive_bytes=4 * 1024 * 1024,
        max_aggregate_bytes=8 * 1024 * 1024,
        zip_workers=1,
        connect_timeout_seconds=1,
        read_timeout_seconds=1,
        pool_timeout_seconds=1,
        operation_timeout_seconds=10,
        max_retries=1,
        retry_backoff_seconds=0,
        idle_expiry_seconds=60,
        response_chunk_bytes=32,
    )


def test_photo_filename_uses_uuid_and_verified_media_type():
    photo_id = uuid.uuid4()

    assert photo_filename(photo_id, "image/jpeg") == (
        f"snapbooth_photo_{photo_id}.jpg"
    )
    with pytest.raises(ValueError):
        photo_filename(photo_id, "image/svg+xml")


def test_parse_byte_range_supports_single_ranges_and_if_range():
    assert parse_byte_range("bytes=2-5", 10, etag='"v1"') == (2, 5)
    assert parse_byte_range("bytes=7-", 10, etag='"v1"') == (7, 9)
    assert parse_byte_range("bytes=-3", 10, etag='"v1"') == (7, 9)
    assert parse_byte_range("bytes=2-", 10, if_range='"old"', etag='"v1"') is None

    with pytest.raises(InvalidByteRange):
        parse_byte_range("bytes=1-2,4-5", 10, etag='"v1"')
    with pytest.raises(InvalidByteRange):
        parse_byte_range("bytes=10-", 10, etag='"v1"')


@pytest.mark.asyncio
async def test_download_manager_builds_partial_zip_and_counts_each_attempt_once(
    image_bytes_factory,
    monkeypatch,
):
    photo_ids = [uuid.uuid4(), uuid.uuid4()]
    image = image_bytes_factory("PNG")

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("first.png"):
            return httpx.Response(
                200,
                headers={
                    "Content-Type": "image/png",
                    "Content-Length": str(len(image)),
                },
                content=image,
            )
        return httpx.Response(
            200,
            headers={"Content-Type": "image/png"},
            content=b"not an image",
        )

    async def source_loader(event_id: uuid.UUID, photo_id: uuid.UUID):
        suffix = "first.png" if photo_id == photo_ids[0] else "second.png"
        return DownloadPhotoSource(
            photo_id=photo_id,
            image_url=(
                "https://res.cloudinary.com/test-cloud/image/upload/"
                f"v123/snapbooth/photos/{suffix}"
            ),
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=None)
    manager = DownloadManager(
        _limits(),
        cloud_name="test-cloud",
        media_client=client,
    )
    await manager.start()

    def reject_local_file_open(*args, **kwargs):
        raise AssertionError("ZIP generation must not open local files.")

    monkeypatch.setattr("builtins.open", reject_local_file_open)
    try:
        operation = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=photo_ids,
            source_loader=source_loader,
        )
        assert operation.task_handle is not None
        await operation.task_handle

        assert operation.state == "ready"
        assert operation.processed_photos == 2
        assert operation.skipped_photos == 1
        assert operation.partial is True
        assert [item["state"] for item in operation.state_transitions] == [
            "queued",
            "preparing",
            "ready",
        ]
        assert operation.archive_buffer is not None
        with zipfile.ZipFile(operation.archive_buffer) as archive:
            assert archive.testzip() is None
            assert archive.namelist() == [
                f"snapbooth_photo_{photo_ids[0]}.png"
            ]
            assert archive.read(archive.namelist()[0]) == image
    finally:
        await manager.shutdown()
        await client.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("retry_status", [429, 503])
async def test_download_manager_retries_throttling_without_inflating_progress(
    retry_status: int,
    image_bytes_factory,
):
    photo_id = uuid.uuid4()
    image = image_bytes_factory("PNG")
    statuses = [retry_status, 200]

    async def handler(request: httpx.Request) -> httpx.Response:
        status_code = statuses.pop(0)
        if status_code == retry_status:
            return httpx.Response(status_code, content=b"")
        return httpx.Response(
            status_code,
            headers={
                "Content-Type": "image/png",
                "Content-Length": str(len(image)),
            },
            content=image,
        )

    async def source_loader(event_id: uuid.UUID, source_id: uuid.UUID):
        return DownloadPhotoSource(
            photo_id=source_id,
            image_url=(
                "https://res.cloudinary.com/test-cloud/image/upload/"
                "v123/snapbooth/photos/photo.png"
            ),
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=None)
    manager = DownloadManager(
        _limits(),
        cloud_name="test-cloud",
        media_client=client,
    )
    await manager.start()
    try:
        operation = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=[photo_id],
            source_loader=source_loader,
        )
        await operation.task_handle

        assert operation.state == "ready"
        assert operation.processed_photos == 1
        assert operation.skipped_photos == 0
    finally:
        await manager.shutdown()
        await client.aclose()


@pytest.mark.asyncio
async def test_download_manager_counts_timeout_as_one_skipped_attempt():
    photo_id = uuid.uuid4()

    async def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("upstream timeout", request=request)

    async def source_loader(event_id: uuid.UUID, source_id: uuid.UUID):
        return DownloadPhotoSource(
            photo_id=source_id,
            image_url=(
                "https://res.cloudinary.com/test-cloud/image/upload/"
                "v123/snapbooth/photos/photo.png"
            ),
        )

    client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        timeout=None,
    )
    manager = DownloadManager(
        _limits(),
        cloud_name="test-cloud",
        media_client=client,
    )
    await manager.start()
    try:
        operation = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=[photo_id],
            source_loader=source_loader,
        )
        await operation.task_handle

        assert operation.state == "failed"
        assert operation.processed_photos == 1
        assert operation.skipped_photos == 1
        assert operation.failure_code == "no_content"
    finally:
        await manager.shutdown()
        await client.aclose()


@pytest.mark.asyncio
async def test_download_manager_marks_all_source_failure_as_failed(
    media_transport_factory,
):
    photo_id = uuid.uuid4()
    client = httpx.AsyncClient(
        transport=media_transport_factory(status_code=404, body=b""),
        timeout=None,
    )

    async def source_loader(event_id: uuid.UUID, source_id: uuid.UUID):
        return DownloadPhotoSource(
            photo_id=source_id,
            image_url=(
                "https://res.cloudinary.com/test-cloud/image/upload/"
                "v123/snapbooth/photos/photo.png"
            ),
        )

    manager = DownloadManager(
        _limits(),
        cloud_name="test-cloud",
        media_client=client,
    )
    await manager.start()
    try:
        operation = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=[photo_id],
            source_loader=source_loader,
        )
        await operation.task_handle

        assert operation.state == "failed"
        assert operation.processed_photos == 1
        assert operation.skipped_photos == 1
        assert operation.archive_buffer is None
        assert operation.failure_code == "no_content"
    finally:
        await manager.shutdown()
        await client.aclose()


@pytest.mark.asyncio
async def test_download_manager_bounds_queued_operations_and_transfers(
    image_bytes_factory,
):
    photo_ids = [uuid.uuid4(), uuid.uuid4()]
    image = image_bytes_factory("PNG")
    release_sources = asyncio.Event()

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={
                "Content-Type": "image/png",
                "Content-Length": str(len(image)),
            },
            content=image,
        )

    async def source_loader(event_id: uuid.UUID, photo_id: uuid.UUID):
        await release_sources.wait()
        return DownloadPhotoSource(
            photo_id=photo_id,
            image_url=(
                "https://res.cloudinary.com/test-cloud/image/upload/"
                f"v123/snapbooth/photos/{photo_id}.png"
            ),
        )

    client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        timeout=None,
    )
    manager = DownloadManager(
        replace(
            _limits(),
            max_queued_operations=1,
            max_preparing_operations=1,
            max_active_transfers=1,
        ),
        cloud_name="test-cloud",
        media_client=client,
    )
    await manager.start()
    try:
        first = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=[photo_ids[0]],
            source_loader=source_loader,
        )
        await asyncio.sleep(0)
        second = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=[photo_ids[1]],
            source_loader=source_loader,
        )
        await asyncio.sleep(0)
        with pytest.raises(DownloadAdmissionUnavailable):
            await manager.create_operation(
                event_id=uuid.uuid4(),
                owner_host_id=uuid.uuid4(),
                photo_ids=[uuid.uuid4()],
                source_loader=source_loader,
            )

        release_sources.set()
        assert first.task_handle is not None
        assert second.task_handle is not None
        await asyncio.gather(first.task_handle, second.task_handle)
        await manager.reserve_transfer(first)
        with pytest.raises(DownloadAdmissionUnavailable):
            await manager.reserve_transfer(second)
        await manager.release_transfer(first)
    finally:
        release_sources.set()
        await manager.shutdown()
        await client.aclose()


@pytest.mark.asyncio
async def test_download_manager_shutdown_releases_ready_archive(
    image_bytes_factory,
):
    photo_id = uuid.uuid4()
    image = image_bytes_factory("PNG")

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={
                "Content-Type": "image/png",
                "Content-Length": str(len(image)),
            },
            content=image,
        )

    async def source_loader(event_id: uuid.UUID, source_id: uuid.UUID):
        return DownloadPhotoSource(
            photo_id=source_id,
            image_url=(
                "https://res.cloudinary.com/test-cloud/image/upload/"
                "v123/snapbooth/photos/photo.png"
            ),
        )

    client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        timeout=None,
    )
    manager = DownloadManager(
        _limits(),
        cloud_name="test-cloud",
        media_client=client,
    )
    await manager.start()
    try:
        operation = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=[photo_id],
            source_loader=source_loader,
        )
        assert operation.task_handle is not None
        await operation.task_handle
        assert operation.archive_buffer is not None
    finally:
        await manager.shutdown()
        await client.aclose()

    assert not manager.operations
    assert operation.archive_buffer is None
    assert operation.zip_file is None


@pytest.mark.asyncio
async def test_concurrent_full_transfers_keep_the_archive_until_both_finish(
    image_bytes_factory,
):
    photo_id = uuid.uuid4()
    image = image_bytes_factory("PNG")

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={
                "Content-Type": "image/png",
                "Content-Length": str(len(image)),
            },
            content=image,
        )

    async def source_loader(event_id: uuid.UUID, source_id: uuid.UUID):
        return DownloadPhotoSource(
            photo_id=source_id,
            image_url=(
                "https://res.cloudinary.com/test-cloud/image/upload/"
                "v123/snapbooth/photos/photo.png"
            ),
        )

    client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        timeout=None,
    )
    manager = DownloadManager(
        _limits(),
        cloud_name="test-cloud",
        media_client=client,
    )
    await manager.start()
    try:
        operation = await manager.create_operation(
            event_id=uuid.uuid4(),
            owner_host_id=uuid.uuid4(),
            photo_ids=[photo_id],
            source_loader=source_loader,
        )
        assert operation.task_handle is not None
        await operation.task_handle
        assert operation.archive_buffer is not None
        expected = operation.archive_buffer.getvalue()
        await manager.reserve_transfer(operation)
        await manager.reserve_transfer(operation)

        async def consume_archive() -> bytes:
            chunks = []
            async for chunk in manager.iter_archive(
                operation,
                0,
                len(expected) - 1,
            ):
                chunks.append(chunk)
            return b"".join(chunks)

        first, second = await asyncio.gather(
            consume_archive(),
            consume_archive(),
        )

        assert first == second == expected
        assert operation.active_transfers == 0
        assert operation.operation_id not in manager.operations
        with pytest.raises(DownloadOperationNotFound):
            await manager.reserve_transfer(operation)
    finally:
        await manager.shutdown()
        await client.aclose()
