"""Opt-in PostgreSQL performance checks for the Event album and outbox."""

import asyncio
import base64
import io
import math
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import socketio
import uvicorn
from PIL import Image
from sqlalchemy import delete, func, insert, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.security import create_jwt_token, hash_reset_token
from app.db.session import get_db
from app.main import asgi_app as socket_app, fastapi_app
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.models.photo_submission_key import PhotoSubmissionKey
from app.models.user import User
from app.realtime import photo_socket
from app.services.photo_outbox_service import (
    enqueue_notification,
    process_outbox_once,
)
from app.services import cloudinary_service

PHOTO_COUNT = 10_000
SUBMISSION_COUNT = 50
NOTIFICATION_SAMPLES = 20
PAGE_SAMPLES = 30


def _disposable_database_url() -> str:
    raw_url = os.environ.get("SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL")
    if not raw_url:
        pytest.skip(
            "Set SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL to an explicitly disposable PostgreSQL database."
        )
    url = make_url(raw_url)
    if not url.drivername.startswith("postgresql"):
        pytest.fail("Performance tests require a PostgreSQL URL.")

    configured = make_url(settings.DATABASE_URL)
    if (
        url.host == configured.host
        and url.port == configured.port
        and url.database == configured.database
    ):
        pytest.fail(
            "The performance URL must not target the configured application database."
        )
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+asyncpg")
    return url.render_as_string(hide_password=False)


def _p95(samples: list[float]) -> float:
    return sorted(samples)[math.ceil(len(samples) * 0.95) - 1]


def _png_data_url() -> str:
    image = Image.new("RGB", (4, 4), color=(18, 90, 160))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _photo_values(
    *,
    event_id: uuid.UUID,
    guest_session_id: uuid.UUID,
    index: int,
    created_at: datetime,
) -> dict:
    photo_id = uuid.uuid4()
    return {
        "id": photo_id,
        "event_id": event_id,
        "guest_session_id": guest_session_id,
        "public_id": f"feature008-performance/{photo_id}",
        "uploader_name": "Performance Guest",
        "image_url": f"https://media.example.test/{photo_id}.png",
        "thumbnail_url": f"https://media.example.test/{photo_id}-thumb.png",
        "layout_type": "single",
        "status": "approved",
        "content_sha256": None,
        "status_before_hidden": None,
        "is_favorite": False,
        "canvas_metadata": None,
        "created_at": created_at - timedelta(microseconds=index),
        "updated_at": created_at - timedelta(microseconds=index),
        "deleted_at": None,
    }


@pytest.mark.asyncio
async def test_album_and_notification_performance_on_disposable_postgres(
    monkeypatch: pytest.MonkeyPatch,
):
    database_url = _disposable_database_url()
    engine = create_async_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=50,
    )
    session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    principals: list[tuple[uuid.UUID, uuid.UUID, str, str]] = []
    event_ids: list[uuid.UUID] = []
    user_id = uuid.uuid4()
    owner_token = ""
    server: uvicorn.Server | None = None
    server_task: asyncio.Task | None = None
    socket_client: socketio.AsyncClient | None = None
    seeded = False

    async def override_get_db():
        async with session_factory() as db:
            try:
                yield db
                await db.commit()
            except Exception:
                await db.rollback()
                raise

    monkeypatch.setattr(photo_socket, "AsyncSessionLocal", session_factory)
    fastapi_app.dependency_overrides[get_db] = override_get_db

    try:
        async with session_factory() as db:
            revision = await db.scalar(text("SELECT version_num FROM alembic_version"))
            assert revision == "004_event_album_gallery", (
                "Upgrade the explicitly disposable database to revision "
                "004_event_album_gallery before running the performance harness."
            )

            host = User(
                id=user_id,
                email=f"feature008-perf-{uuid.uuid4().hex}@example.test",
                hashed_password="performance-test",
                full_name="Feature 008 Performance Host",
                role="host",
                is_active=True,
            )
            db.add(host)
            await db.flush()
            events = [
                Event(
                    id=uuid.uuid4(),
                    host_id=host.id,
                    title=f"Feature 008 Performance Event {index}",
                    event_code=uuid.uuid4().hex[:8].upper(),
                    qr_code_url="https://example.test/qr.png",
                    status="active",
                    is_moderated=True,
                    allowed_layouts=["single", "1x4", "2x2", "polaroid"],
                )
                for index in range(2)
            ]
            db.add_all(events)
            await db.flush()
            event_ids.extend(event.id for event in events)

            seed_guest = GuestSession(
                id=uuid.uuid4(),
                event_id=events[0].id,
                display_name="Album Seed Guest",
                token_hash=hash_reset_token(uuid.uuid4().hex),
            )
            db.add(seed_guest)
            await db.flush()

            now = datetime.now(timezone.utc)
            async with db.begin_nested():
                for start in range(0, PHOTO_COUNT, 1_000):
                    rows = [
                        _photo_values(
                            event_id=events[0].id,
                            guest_session_id=seed_guest.id,
                            index=index,
                            created_at=now,
                        )
                        for index in range(start, min(start + 1_000, PHOTO_COUNT))
                    ]
                    await db.execute(insert(Photo), rows)

            for index in range(SUBMISSION_COUNT):
                event = events[index % len(events)]
                guest_id = uuid.uuid4()
                token = create_jwt_token(
                    subject=str(guest_id),
                    role="guest",
                    token_type="guest",
                    expires_delta=timedelta(hours=1),
                    extra_claims={
                        "event_id": str(event.id),
                        "nickname": f"Load Guest {index}",
                    },
                )
                db.add(
                    GuestSession(
                        id=guest_id,
                        event_id=event.id,
                        display_name=f"Load Guest {index}",
                        token_hash=hash_reset_token(token),
                    )
                )
                principals.append(
                    (event.id, guest_id, event.event_code, token)
                )
            await db.commit()
            seeded = True

        owner_token = create_jwt_token(
            subject=str(user_id),
            role="host",
            token_type="access",
            expires_delta=timedelta(hours=1),
        )

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fastapi_app),
            base_url="http://feature008-performance",
        ) as api_client:
            page_latencies = []
            album_url = (
                f"/api/v1/photos/event/{event_ids[0]}?page=1&size=20"
            )
            for _ in range(PAGE_SAMPLES):
                started = time.perf_counter()
                response = await api_client.get(
                    album_url,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )
                page_latencies.append(time.perf_counter() - started)
                assert response.status_code == 200
                assert len(response.json()["data"]) == 20
                assert response.headers["X-Total-Count"] == str(PHOTO_COUNT)

        page_p95 = _p95(page_latencies)
        assert page_p95 < 1.0, (
            f"Authorized first-page album p95 was {page_p95:.4f}s (limit: 1.0s)."
        )

        received_notifications: asyncio.Queue[float] = asyncio.Queue()
        socket_client = socketio.AsyncClient(
            reconnection=False,
            logger=False,
            engineio_logger=False,
        )

        @socket_client.on("new_photo_approved")
        async def record_notification(_payload: dict):
            await received_notifications.put(time.perf_counter())

        server = uvicorn.Server(
            uvicorn.Config(
                socket_app,
                host="127.0.0.1",
                port=0,
                lifespan="off",
                log_level="critical",
            )
        )
        server_task = asyncio.create_task(server.serve())
        for _ in range(200):
            if server.started:
                break
            if server_task.done():
                await server_task
            await asyncio.sleep(0.025)
        assert server.started and server.servers, "Socket.IO ASGI server did not start."
        port = server.servers[0].sockets[0].getsockname()[1]
        await socket_client.connect(
            f"http://127.0.0.1:{port}",
            auth={"token": owner_token},
            transports=["websocket"],
        )
        join_result = await socket_client.call(
            "join_event",
            {"event_id": str(event_ids[0])},
            timeout=5,
        )
        assert join_result == {
            "success": True,
            "event_id": str(event_ids[0]),
        }

        notification_latencies = []
        for index in range(NOTIFICATION_SAMPLES):
            async with session_factory() as db:
                photo = Photo(
                    **_photo_values(
                        event_id=event_ids[0],
                        guest_session_id=seed_guest.id,
                        index=PHOTO_COUNT + index,
                        created_at=datetime.now(timezone.utc),
                    )
                )
                db.add(photo)
                await db.flush()
                enqueue_notification(
                    db,
                    event_id=event_ids[0],
                    photo_id=photo.id,
                    work_type="new_photo_approved",
                    payload={"photo_id": str(photo.id)},
                )
                await db.commit()
            committed_at = time.perf_counter()
            assert await process_outbox_once(session_factory, photo_socket.sio)
            delivered_at = await asyncio.wait_for(
                received_notifications.get(),
                timeout=5,
            )
            notification_latencies.append(delivered_at - committed_at)

        notification_p95 = _p95(notification_latencies)
        assert notification_p95 < 2.0, (
            f"Commit-to-client notification p95 was {notification_p95:.4f}s "
            "(limit: 2.0s)."
        )

        uploaded_public_ids: list[str] = []

        async def fake_cloudinary_upload(image_bytes: bytes, public_id: str) -> dict:
            await asyncio.sleep(0)
            uploaded_public_ids.append(public_id)
            return {
                "secure_url": f"https://media.example.test/{public_id}.png",
                "public_id": f"snapbooth/photos/{public_id}",
            }

        monkeypatch.setattr(
            cloudinary_service,
            "upload_photo_image",
            fake_cloudinary_upload,
        )
        image_data = _png_data_url()
        event_codes = {
            event_id: event_code
            for event_id, _guest_id, event_code, _token in principals
        }
        loop_gaps: list[float] = []
        stop_heartbeat = asyncio.Event()

        async def heartbeat():
            previous = loop.time()
            while not stop_heartbeat.is_set():
                await asyncio.sleep(0.01)
                current = loop.time()
                loop_gaps.append(current - previous)
                previous = current

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fastapi_app),
            base_url="http://feature008-performance",
            timeout=60,
        ) as api_client:
            heartbeat_task = asyncio.create_task(heartbeat())
            try:
                submission_responses = await asyncio.gather(
                    *(
                        api_client.post(
                            "/api/v1/photos",
                            headers={"Authorization": f"Bearer {token}"},
                            json={
                                "event_code": event_codes[event_id],
                                "guest_session_id": str(guest_id),
                                "uploader_name": f"Load Guest {index}",
                                "image_data": image_data,
                                "layout_type": "single",
                            },
                        )
                        for index, (event_id, guest_id, _code, token) in enumerate(
                            principals
                        )
                    )
                )
                foreign_event_response = await api_client.get(
                    f"/api/v1/photos/event/{event_ids[1]}",
                    headers={
                        "Authorization": f"Bearer {principals[0][3]}"
                    },
                )
            finally:
                stop_heartbeat.set()
                await heartbeat_task

        assert all(response.status_code == 201 for response in submission_responses), [
            (response.status_code, response.text)
            for response in submission_responses
            if response.status_code != 201
        ]
        assert len(uploaded_public_ids) == SUBMISSION_COUNT
        assert len(set(uploaded_public_ids)) == SUBMISSION_COUNT
        assert foreign_event_response.status_code == 403
        assert "https://media.example.test" not in foreign_event_response.text
        assert len(loop_gaps) > 0
        max_loop_gap = max(loop_gaps)
        assert max_loop_gap < 1.0, (
            f"Event-loop heartbeat stalled for {max_loop_gap:.4f}s during concurrent uploads."
        )
        async with session_factory() as db:
            submitted_count = await db.scalar(
                select(func.count())
                .select_from(Photo)
                .where(
                    Photo.guest_session_id.in_(
                        [guest_id for _event_id, guest_id, _code, _token in principals]
                    )
                )
            )
            by_event = dict(
                (
                    await db.execute(
                        select(Photo.event_id, func.count())
                        .where(
                            Photo.guest_session_id.in_(
                                [
                                    guest_id
                                    for _event_id, guest_id, _code, _token in principals
                                ]
                            )
                        )
                        .group_by(Photo.event_id)
                    )
                ).all()
            )
            assert submitted_count == SUBMISSION_COUNT
            assert by_event == {
                event_ids[0]: SUBMISSION_COUNT // 2,
                event_ids[1]: SUBMISSION_COUNT // 2,
            }

        print(
            "Feature 008 performance results: "
            f"authorized_first_page_p95={page_p95:.4f}s; "
            f"commit_to_client_notification_p95={notification_p95:.4f}s; "
            f"concurrent_submissions={SUBMISSION_COUNT}; "
            f"max_event_loop_heartbeat_gap={max_loop_gap:.4f}s"
        )
    finally:
        if socket_client is not None and socket_client.connected:
            await socket_client.disconnect()
        if server is not None:
            server.should_exit = True
        if server_task is not None:
            await asyncio.wait_for(server_task, timeout=15)
        fastapi_app.dependency_overrides.pop(get_db, None)

        if seeded:
            async with session_factory() as db:
                await db.execute(
                    delete(PhotoEventOutbox).where(
                        PhotoEventOutbox.event_id.in_(event_ids)
                    )
                )
                await db.execute(
                    delete(PhotoSubmissionKey).where(
                        PhotoSubmissionKey.guest_session_id.in_(
                            [
                                guest_id
                                for _event_id, guest_id, _code, _token in principals
                            ]
                        )
                    )
                )
                await db.execute(
                    delete(Photo).where(Photo.event_id.in_(event_ids))
                )
                await db.execute(
                    delete(GuestSession).where(GuestSession.event_id.in_(event_ids))
                )
                await db.execute(delete(Event).where(Event.id.in_(event_ids)))
                await db.execute(delete(User).where(User.id == user_id))
                await db.commit()
        await engine.dispose()
