"""PostgreSQL-only concurrent photo submission regression."""

import asyncio
import base64
import io
import os
import uuid
from datetime import timedelta

import httpx
import pytest
from PIL import Image
from sqlalchemy import delete, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import create_jwt_token, hash_reset_token
from app.db.session import get_db
from app.main import fastapi_app
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.models.photo_submission_key import PhotoSubmissionKey
from app.models.user import User
from app.services import cloudinary_service


def _disposable_database_url() -> str:
    raw_url = os.environ.get("SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL")
    if not raw_url:
        pytest.skip(
            "Set SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL to an explicitly disposable PostgreSQL database."
        )
    url = make_url(raw_url)
    if not url.drivername.startswith("postgresql"):
        pytest.fail("Concurrent submission tests require PostgreSQL.")
    configured = make_url(settings.DATABASE_URL)
    if (
        url.host == configured.host
        and url.port == configured.port
        and url.database == configured.database
    ):
        pytest.fail(
            "The concurrent submission test must not target the configured application database."
        )
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+asyncpg")
    return url.render_as_string(hide_password=False)


def _image_data_url() -> str:
    image = Image.new("RGB", (4, 4), color=(18, 90, 160))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(
        buffer.getvalue()
    ).decode("ascii")


@pytest.mark.asyncio
async def test_concurrent_identical_submissions_keep_one_photo_and_one_cloudinary_object(
    monkeypatch: pytest.MonkeyPatch,
):
    database_url = _disposable_database_url()
    engine = create_async_engine(database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    user_id = uuid.uuid4()
    event_id = uuid.uuid4()
    guest_id = uuid.uuid4()
    seeded = False

    async def override_get_db():
        async with session_factory() as db:
            try:
                yield db
                await db.commit()
            except Exception:
                await db.rollback()
                raise

    fastapi_app.dependency_overrides[get_db] = override_get_db
    upload_count = 0
    uploaded_ids: list[str] = []
    deleted_ids: list[str] = []
    both_uploads_started = asyncio.Event()

    async def fake_upload(_image_bytes: bytes, public_id: str) -> dict:
        nonlocal upload_count
        upload_count += 1
        full_public_id = f"snapbooth/photos/{public_id}"
        uploaded_ids.append(full_public_id)
        if upload_count == 2:
            both_uploads_started.set()
        await asyncio.wait_for(both_uploads_started.wait(), timeout=10)
        return {
            "secure_url": f"https://media.example.test/{public_id}.png",
            "public_id": full_public_id,
        }

    async def fake_delete(public_id: str) -> dict:
        deleted_ids.append(public_id)
        return {"result": "ok"}

    monkeypatch.setattr(cloudinary_service, "upload_photo_image", fake_upload)
    monkeypatch.setattr(cloudinary_service, "delete_asset_image", fake_delete)

    try:
        async with session_factory() as db:
            revision = await db.scalar(text("SELECT version_num FROM alembic_version"))
            assert revision == "004_event_album_gallery"
            host = User(
                id=user_id,
                email=f"feature008-concurrency-{uuid.uuid4().hex}@example.test",
                hashed_password="concurrency-test",
                full_name="Feature 008 Concurrency Host",
                role="host",
                is_active=True,
            )
            event = Event(
                id=event_id,
                host_id=user_id,
                title="Feature 008 Concurrent Event",
                event_code=uuid.uuid4().hex[:8].upper(),
                qr_code_url="https://example.test/qr.png",
                status="active",
                is_moderated=True,
                allowed_layouts=["single", "1x4", "2x2", "polaroid"],
            )
            token = create_jwt_token(
                subject=str(guest_id),
                role="guest",
                token_type="guest",
                expires_delta=timedelta(hours=1),
                extra_claims={
                    "event_id": str(event_id),
                    "nickname": "Concurrent Guest",
                },
            )
            guest = GuestSession(
                id=guest_id,
                event_id=event_id,
                display_name="Concurrent Guest",
                token_hash=hash_reset_token(token),
            )
            db.add_all([host, event, guest])
            await db.commit()
            seeded = True
            event_code = event.event_code

        payload = {
            "event_code": event_code,
            "guest_session_id": str(guest_id),
            "uploader_name": "Untrusted Name",
            "image_data": _image_data_url(),
            "layout_type": "single",
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fastapi_app),
            base_url="http://feature008-concurrency",
            timeout=30,
        ) as client:
            responses = await asyncio.gather(
                *(
                    client.post(
                        "/api/v1/photos",
                        headers={
                            "Authorization": f"Bearer {token}",
                            "Idempotency-Key": "concurrent-identical-photo",
                        },
                        json=payload,
                    )
                    for _ in range(2)
                )
            )

        assert sorted(response.status_code for response in responses) == [200, 201]
        assert (
            responses[0].json()["data"]["id"]
            == responses[1].json()["data"]["id"]
        )
        assert upload_count == 2
        assert len(set(uploaded_ids)) == 2

        async with session_factory() as db:
            photos_count = await db.scalar(
                select(func.count()).select_from(Photo).where(
                    Photo.event_id == event_id
                )
            )
            keys_count = await db.scalar(
                select(func.count())
                .select_from(PhotoSubmissionKey)
                .where(PhotoSubmissionKey.guest_session_id == guest_id)
            )
            photo = await db.scalar(
                select(Photo).where(Photo.event_id == event_id)
            )
            assert photos_count == 1
            assert keys_count == 1
            assert photo is not None
            assert photo.public_id in uploaded_ids
            assert deleted_ids == [next(item for item in uploaded_ids if item != photo.public_id)]
    finally:
        fastapi_app.dependency_overrides.pop(get_db, None)
        if seeded:
            async with session_factory() as db:
                await db.execute(
                    delete(PhotoEventOutbox).where(
                        PhotoEventOutbox.event_id == event_id
                    )
                )
                await db.execute(
                    delete(PhotoSubmissionKey).where(
                        PhotoSubmissionKey.guest_session_id == guest_id
                    )
                )
                await db.execute(delete(Photo).where(Photo.event_id == event_id))
                await db.execute(
                    delete(GuestSession).where(GuestSession.id == guest_id)
                )
                await db.execute(delete(Event).where(Event.id == event_id))
                await db.execute(delete(User).where(User.id == user_id))
                await db.commit()
        await engine.dispose()
