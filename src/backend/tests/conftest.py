import asyncio
from io import BytesIO
import uuid
from datetime import datetime, timedelta, timezone
from typing import AsyncGenerator

import httpx
import pytest
from PIL import Image
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.security import create_jwt_token, hash_reset_token
from app.db.base import Base
from app.db.session import get_db
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.user import User
from app.main import fastapi_app as app
from app.services.download_service import DownloadLimits, DownloadManager

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


class ChunkedMediaStream(httpx.AsyncByteStream):
    def __init__(self, content: bytes, chunk_size: int) -> None:
        self.content = content
        self.chunk_size = chunk_size

    async def __aiter__(self):
        for offset in range(0, len(self.content), self.chunk_size):
            yield self.content[offset : offset + self.chunk_size]


@pytest.fixture()
def image_bytes_factory():
    def build(image_format: str = "PNG") -> bytes:
        output = BytesIO()
        Image.new("RGB", (3, 2), color=(20, 80, 140)).save(
            output,
            format=image_format,
        )
        return output.getvalue()

    return build


@pytest.fixture()
def media_transport_factory(image_bytes_factory):
    def build(
        *,
        status_code: int = 200,
        image_format: str = "PNG",
        body: bytes | None = None,
        declared_length: int | None = None,
        include_content_length: bool = True,
        delay_seconds: float = 0,
        exception: Exception | None = None,
        chunk_size: int = 7,
        extra_headers: dict[str, str] | None = None,
    ) -> httpx.MockTransport:
        content = image_bytes_factory(image_format) if body is None else body

        async def handler(request: httpx.Request) -> httpx.Response:
            if delay_seconds:
                await asyncio.sleep(delay_seconds)
            if exception is not None:
                raise exception

            headers = {
                "Content-Type": f"image/{image_format.lower()}",
                **(extra_headers or {}),
            }
            if include_content_length:
                headers["Content-Length"] = str(
                    len(content) if declared_length is None else declared_length
                )
            return httpx.Response(
                status_code,
                headers=headers,
                stream=ChunkedMediaStream(content, chunk_size),
            )

        return httpx.MockTransport(handler)

    return build


@pytest.fixture()
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a fresh isolated in-memory async database session per test."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSessionLocal = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with TestSessionLocal() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture()
async def async_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an httpx.AsyncClient bound to the FastAPI app with overridden DB session."""

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        try:
            yield db_session
            await db_session.commit()
        except Exception:
            await db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture()
async def download_runtime(
    async_client: AsyncClient,
    db_session: AsyncSession,
    media_transport_factory,
) -> AsyncGenerator[DownloadManager, None]:
    media_client = httpx.AsyncClient(
        transport=media_transport_factory(image_format="PNG"),
        timeout=None,
    )
    manager = DownloadManager(
        DownloadLimits(
            max_queued_operations=4,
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
        ),
        cloud_name="test-cloud",
        media_client=media_client,
    )
    await manager.start()
    old_values = (
        app.state.download_http_client,
        app.state.download_manager,
        app.state.download_session_factory,
    )
    app.state.download_http_client = media_client
    app.state.download_manager = manager
    app.state.download_session_factory = async_sessionmaker(
        bind=db_session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )
    try:
        yield manager
    finally:
        await manager.shutdown()
        await media_client.aclose()
        (
            app.state.download_http_client,
            app.state.download_manager,
            app.state.download_session_factory,
        ) = old_values


@pytest.fixture()
async def authorization_principals(db_session: AsyncSession) -> dict:
    """Create persisted Guest, Host, Admin, and cross-Event authorization fixtures."""
    host = User(
        email=f"host-{uuid.uuid4().hex}@snapbooth.test",
        hashed_password="test-hash",
        role="host",
        is_active=True,
        full_name="Album Host",
    )
    other_host = User(
        email=f"other-host-{uuid.uuid4().hex}@snapbooth.test",
        hashed_password="test-hash",
        role="host",
        is_active=True,
        full_name="Other Album Host",
    )
    admin = User(
        email=f"admin-{uuid.uuid4().hex}@snapbooth.test",
        hashed_password="test-hash",
        role="admin",
        is_active=True,
        full_name="Album Admin",
    )
    inactive_admin = User(
        email=f"inactive-admin-{uuid.uuid4().hex}@snapbooth.test",
        hashed_password="test-hash",
        role="admin",
        is_active=False,
        full_name="Inactive Admin",
    )
    deleted_admin = User(
        email=f"deleted-admin-{uuid.uuid4().hex}@snapbooth.test",
        hashed_password="test-hash",
        role="admin",
        is_active=True,
        full_name="Deleted Admin",
    )
    deleted_admin.deleted_at = datetime.now(timezone.utc)
    db_session.add_all([host, other_host, admin, inactive_admin, deleted_admin])
    await db_session.flush()

    event = Event(
        host_id=host.id,
        title="Authorized Album",
        event_code=uuid.uuid4().hex[:8].upper(),
        qr_code_url="https://example.test/qr.png",
        status="active",
        allowed_layouts=["single", "1x4", "2x2", "polaroid"],
    )
    other_event = Event(
        host_id=other_host.id,
        title="Other Album",
        event_code=uuid.uuid4().hex[:8].upper(),
        qr_code_url="https://example.test/qr.png",
        status="active",
        allowed_layouts=["single", "1x4", "2x2", "polaroid"],
    )
    db_session.add_all([event, other_event])
    await db_session.flush()

    def user_token(user: User) -> str:
        return create_jwt_token(
            subject=str(user.id),
            role=user.role,
            token_type="access",
            expires_delta=timedelta(hours=1),
        )

    async def create_guest(target_event: Event, display_name: str) -> tuple[GuestSession, str]:
        guest_id = uuid.uuid4()
        token = create_jwt_token(
            subject=str(guest_id),
            role="guest",
            token_type="guest",
            expires_delta=timedelta(hours=1),
            extra_claims={
                "event_id": str(target_event.id),
                "nickname": display_name,
            },
        )
        guest_session = GuestSession(
            id=guest_id,
            event_id=target_event.id,
            display_name=display_name,
            token_hash=hash_reset_token(token),
        )
        db_session.add(guest_session)
        await db_session.flush()
        return guest_session, token

    guest, guest_token = await create_guest(event, "Guest One")
    other_guest, other_guest_token = await create_guest(other_event, "Guest Two")
    return {
        "host": host,
        "host_token": user_token(host),
        "other_host": other_host,
        "other_host_token": user_token(other_host),
        "admin": admin,
        "admin_token": user_token(admin),
        "inactive_admin": inactive_admin,
        "inactive_admin_token": user_token(inactive_admin),
        "deleted_admin": deleted_admin,
        "deleted_admin_token": user_token(deleted_admin),
        "event": event,
        "other_event": other_event,
        "guest": guest,
        "guest_token": guest_token,
        "other_guest": other_guest,
        "other_guest_token": other_guest_token,
    }
