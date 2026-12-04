import uuid
from datetime import timedelta
from typing import AsyncGenerator

import pytest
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

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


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
    db_session.add_all([host, other_host, admin])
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
        "event": event,
        "other_event": other_event,
        "guest": guest,
        "guest_token": guest_token,
        "other_guest": other_guest,
        "other_guest_token": other_guest_token,
    }
