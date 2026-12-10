"""Opt-in synthetic Feature 009 resource observations (never deployment proof)."""

import asyncio
import io
import os
import time
import tracemalloc
import uuid

import httpx
import pytest
from PIL import Image
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import fastapi_app
from app.models.event import Event
from app.models.photo import Photo
from app.services.download_service import DownloadLimits, DownloadManager


pytestmark = pytest.mark.skipif(
    os.environ.get("SNAPBOOTH_RUN_PHOTO_DOWNLOAD_PERFORMANCE") != "1",
    reason="Set SNAPBOOTH_RUN_PHOTO_DOWNLOAD_PERFORMANCE=1 to run synthetic observations.",
)


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _png(size: int) -> bytes:
    output = io.BytesIO()
    Image.effect_noise((size, size), 100).convert("RGB").save(
        output,
        format="PNG",
    )
    return output.getvalue()


def _new_event(host_id: uuid.UUID, title: str) -> Event:
    return Event(
        host_id=host_id,
        title=title,
        event_code=uuid.uuid4().hex[:8].upper(),
        qr_code_url="https://example.test/qr.png",
        status="active",
        allowed_layouts=["single", "1x4", "2x2", "polaroid"],
    )


def _new_photo(
    event_id: uuid.UUID,
    guest_session_id: uuid.UUID,
    photo_id: uuid.UUID,
) -> Photo:
    return Photo(
        id=photo_id,
        event_id=event_id,
        guest_session_id=guest_session_id,
        public_id=f"snapbooth/performance/{photo_id}",
        uploader_name="Synthetic Performance Guest",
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
async def test_synthetic_download_resource_observations(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    image_bytes_factory,
):
    assert db_session.bind.dialect.name == "sqlite"
    assert db_session.bind.url.database == ":memory:", (
        "The synthetic harness must use the isolated in-memory test database."
    )

    principals = authorization_principals
    host_id = principals["host"].id
    guest_id = principals["guest"].id
    host_token = principals["host_token"]
    small_media = image_bytes_factory("PNG")
    medium_media = _png(512)
    unusual_media = _png(1024)
    media_by_photo_id: dict[str, bytes] = {}

    async def media_handler(request: httpx.Request) -> httpx.Response:
        photo_key = request.url.path.rsplit("/", 1)[-1].removesuffix(".png")
        body = media_by_photo_id[photo_key]
        await asyncio.sleep(0.001)
        return httpx.Response(
            200,
            headers={
                "Content-Type": "image/png",
                "Content-Length": str(len(body)),
            },
            content=body,
        )

    media_client = httpx.AsyncClient(
        transport=httpx.MockTransport(media_handler),
        timeout=None,
    )
    manager = DownloadManager(
        DownloadLimits(
            max_queued_operations=8,
            max_preparing_operations=2,
            max_ready_archives=8,
            max_active_transfers=4,
            max_media_transfers=4,
            max_source_bytes=3 * 1024 * 1024,
            max_archive_bytes=32 * 1024 * 1024,
            max_aggregate_bytes=96 * 1024 * 1024,
            zip_workers=2,
            connect_timeout_seconds=2,
            read_timeout_seconds=10,
            pool_timeout_seconds=2,
            operation_timeout_seconds=600,
            max_retries=1,
            retry_backoff_seconds=0,
            idle_expiry_seconds=300,
            response_chunk_bytes=64 * 1024,
        ),
        cloud_name="test-cloud",
        media_client=media_client,
    )
    await manager.start()
    previous_manager = fastapi_app.state.download_manager
    fastapi_app.state.download_manager = manager
    measurements: list[dict[str, float | int | str]] = []
    loop_gaps: list[float] = []
    stop_heartbeat = asyncio.Event()

    async def heartbeat() -> None:
        previous = asyncio.get_running_loop().time()
        while not stop_heartbeat.is_set():
            await asyncio.sleep(0.005)
            current = asyncio.get_running_loop().time()
            loop_gaps.append(current - previous)
            previous = current

    async def seed_event(
        title: str,
        count: int,
        media: bytes,
    ) -> tuple[uuid.UUID, str, list[uuid.UUID]]:
        event = _new_event(host_id, title)
        db_session.add(event)
        await db_session.flush()
        event_id = event.id
        event_code = event.event_code
        photo_ids = [uuid.uuid4() for _ in range(count)]
        db_session.add_all(
            [
                _new_photo(event_id, guest_id, photo_id)
                for photo_id in photo_ids
            ]
        )
        for photo_id in photo_ids:
            media_by_photo_id[str(photo_id)] = media
        await db_session.commit()
        return event_id, event_code, photo_ids

    async def create_operation(event_code: str) -> uuid.UUID:
        response = await async_client.post(
            f"/api/v1/photos/event/{event_code}/downloads",
            headers=_auth(host_token),
        )
        assert response.status_code == 202
        return uuid.UUID(response.json()["data"]["operation_id"])

    tracemalloc.start()
    cpu_started = time.process_time()
    total_started = time.perf_counter()
    heartbeat_task = asyncio.create_task(heartbeat())
    try:
        for photo_count in (500, 501):
            event_id, event_code, _ = await seed_event(
                f"Synthetic approved {photo_count}-photo album",
                photo_count,
                small_media,
            )
            eligible_count = await db_session.scalar(
                select(func.count()).select_from(Photo).where(
                    Photo.event_id == event_id,
                    Photo.status == "approved",
                    Photo.deleted_at.is_(None),
                )
            )
            assert eligible_count == photo_count

            started = time.perf_counter()
            operation_id = await create_operation(event_code)
            operation = manager.operations[operation_id]
            assert operation.task_handle is not None
            event_api_started = time.perf_counter()
            event_request = asyncio.create_task(
                async_client.get(
                    f"/api/v1/photos/event/{event_id}",
                    headers=_auth(host_token),
                )
            )
            event_response = await event_request
            event_latency = time.perf_counter() - event_api_started
            await operation.task_handle
            assert event_response.status_code == 200
            assert operation.state == "ready"
            assert operation.processed_photos == photo_count
            assert operation.skipped_photos == 0
            measurements.append(
                {
                    "scenario": f"{photo_count}-approved-photos",
                    "photos": photo_count,
                    "archive_bytes": operation.archive_size,
                    "aggregate_source_bytes": photo_count * len(small_media),
                    "operation_seconds": time.perf_counter() - started,
                    "event_api_response_seconds": event_latency,
                }
            )
            archive_response = await async_client.get(
                f"/api/v1/photos/downloads/{operation_id}/file",
                headers=_auth(host_token),
            )
            assert archive_response.status_code == 200

        large_event_id, large_event_code, _ = await seed_event(
            "Synthetic large aggregate and unusually large source",
            8,
            medium_media,
        )
        unusual_photo_id = uuid.uuid4()
        db_session.add(_new_photo(large_event_id, guest_id, unusual_photo_id))
        media_by_photo_id[str(unusual_photo_id)] = unusual_media
        await db_session.commit()
        started = time.perf_counter()
        large_operation_id = await create_operation(
            large_event_code,
        )
        large_operation = manager.operations[large_operation_id]
        await large_operation.task_handle
        measurements.append(
            {
                "scenario": "larger-aggregate-and-unusually-large-source",
                "photos": large_operation.total_photos,
                "archive_bytes": large_operation.archive_size,
                "aggregate_source_bytes": (
                    8 * len(medium_media) + len(unusual_media)
                ),
                "operation_seconds": time.perf_counter() - started,
                "largest_source_bytes": len(unusual_media),
            }
        )

        _, concurrent_event_code, _ = await seed_event(
            "Synthetic overlapping preparations and transfers",
            8,
            medium_media,
        )
        first_id, second_id = await asyncio.gather(
            create_operation(concurrent_event_code),
            create_operation(concurrent_event_code),
        )
        first_operation = manager.operations[first_id]
        second_operation = manager.operations[second_id]
        assert first_operation.task_handle is not None
        assert second_operation.task_handle is not None
        await asyncio.gather(
            first_operation.task_handle,
            second_operation.task_handle,
        )
        concurrent_archive_bytes = (
            first_operation.archive_size + second_operation.archive_size
        )
        transfer_started = time.perf_counter()
        first_file, second_file = await asyncio.gather(
            async_client.get(
                f"/api/v1/photos/downloads/{first_id}/file",
                headers=_auth(host_token),
            ),
            async_client.get(
                f"/api/v1/photos/downloads/{second_id}/file",
                headers=_auth(host_token),
            ),
        )
        assert first_file.status_code == second_file.status_code == 200
        measurements.append(
            {
                "scenario": "overlapping-preparations-and-transfers",
                "photos": first_operation.total_photos + second_operation.total_photos,
                "archive_bytes": concurrent_archive_bytes,
                "transfer_seconds": time.perf_counter() - transfer_started,
            }
        )
    finally:
        stop_heartbeat.set()
        await heartbeat_task
        _, peak_memory = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        fastapi_app.state.download_manager = previous_manager
        await manager.shutdown()
        await media_client.aclose()

    assert loop_gaps
    print(
        "Synthetic Feature 009 observations (not deployment approval): "
        f"scenarios={measurements}; "
        f"cpu_seconds={time.process_time() - cpu_started:.4f}; "
        f"wall_seconds={time.perf_counter() - total_started:.4f}; "
        f"tracemalloc_peak_bytes={peak_memory}; "
        f"max_event_loop_gap_seconds={max(loop_gaps):.4f}"
    )
