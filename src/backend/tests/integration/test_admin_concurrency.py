"""PostgreSQL-only concurrency checks for Admin state transitions."""

import asyncio
import os
import uuid
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.security import create_jwt_token
from app.db.session import get_db
from app.main import fastapi_app
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.moderation import AuditLog, Report
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.models.user import User


def _disposable_database_url() -> str:
    raw_url = os.environ.get("SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL")
    if not raw_url:
        pytest.skip(
            "Set SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL to an explicitly disposable PostgreSQL database."
        )
    url = make_url(raw_url)
    if not url.drivername.startswith("postgresql"):
        pytest.fail("Admin concurrency tests require PostgreSQL.")
    configured = make_url(settings.DATABASE_URL)
    if (
        url.host == configured.host
        and url.port == configured.port
        and url.database == configured.database
    ):
        pytest.fail(
            "Admin concurrency tests must not target the configured application database."
        )
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+asyncpg")
    return url.render_as_string(hide_password=False)


def _photo(
    event_id: uuid.UUID,
    guest_id: uuid.UUID,
    status: str,
    photo_id: uuid.UUID,
) -> Photo:
    return Photo(
        id=photo_id,
        event_id=event_id,
        guest_session_id=guest_id,
        public_id=f"admin-concurrency/{photo_id}",
        uploader_name="Concurrency Guest",
        image_url="https://media.example.test/concurrency.jpg",
        thumbnail_url="https://media.example.test/concurrency-thumb.jpg",
        layout_type="single",
        status=status,
    )


@pytest.mark.asyncio
async def test_concurrent_host_actions_photo_moderation_and_report_resolution():
    database_url = _disposable_database_url()
    engine = create_async_engine(database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    admin_id = uuid.uuid4()
    host_id = uuid.uuid4()
    event_id = uuid.uuid4()
    guest_id = uuid.uuid4()
    moderation_photo_id = uuid.uuid4()
    report_photo_id = uuid.uuid4()
    report_ids = [uuid.uuid4(), uuid.uuid4()]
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
    try:
        async with session_factory() as db:
            revision = await db.scalar(text("SELECT version_num FROM alembic_version"))
            assert revision == "005_admin_session_revision"
            admin = User(
                id=admin_id,
                email=f"admin-{admin_id.hex}@example.test",
                full_name="Concurrency Admin",
                role="admin",
                is_active=True,
                session_revision=0,
            )
            host = User(
                id=host_id,
                email=f"host-{host_id.hex}@example.test",
                full_name="Concurrency Host",
                role="host",
                is_active=True,
                session_revision=0,
            )
            event = Event(
                id=event_id,
                host_id=host_id,
                title="Admin Concurrency Event",
                event_code=uuid.uuid4().hex[:8].upper(),
                qr_code_url="https://example.test/qr.png",
                status="active",
                allowed_layouts=["single"],
            )
            guest = GuestSession(
                id=guest_id,
                event_id=event_id,
                display_name="Concurrency Guest",
                token_hash="admin-concurrency-guest",
            )
            moderation_photo = _photo(
                event_id,
                guest_id,
                "pending",
                moderation_photo_id,
            )
            report_photo = _photo(
                event_id,
                guest_id,
                "approved",
                report_photo_id,
            )
            reports = [
                Report(
                    id=report_id,
                    photo_id=report_photo_id,
                    reporter_name=f"Guest {index}",
                    reason="Concurrent report",
                    status="pending",
                )
                for index, report_id in enumerate(report_ids)
            ]
            db.add_all(
                [
                    admin,
                    host,
                    event,
                    guest,
                    moderation_photo,
                    report_photo,
                    *reports,
                ]
            )
            await db.commit()
            seeded = True

        admin_token = create_jwt_token(
            subject=str(admin_id),
            role="admin",
            token_type="access",
            expires_delta=timedelta(hours=1),
            extra_claims={"session_revision": 0},
        )
        headers = {"Authorization": f"Bearer {admin_token}"}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=fastapi_app),
            base_url="http://admin-concurrency",
            timeout=30,
        ) as client:
            suspension_responses = await asyncio.gather(
                *(
                    client.post(
                        f"/api/v1/admin/hosts/{host_id}/suspend",
                        headers=headers,
                        json={"reason": "Concurrent moderation"},
                    )
                    for _ in range(2)
                )
            )
            assert sorted(
                response.status_code for response in suspension_responses
            ) == [200, 409]

            moderation_responses = await asyncio.gather(
                client.patch(
                    f"/api/v1/admin/photos/{moderation_photo_id}/moderation",
                    headers=headers,
                    json={"action": "approve"},
                ),
                client.patch(
                    f"/api/v1/admin/photos/{moderation_photo_id}/moderation",
                    headers=headers,
                    json={"action": "reject"},
                ),
            )
            assert sorted(
                response.status_code for response in moderation_responses
            ) == [200, 409]

            report_responses = await asyncio.gather(
                *(
                    client.post(
                        f"/api/v1/admin/reports/{report_id}/resolve",
                        headers=headers,
                        json={"decision": "accept"},
                    )
                    for report_id in report_ids
                )
            )
            assert [response.status_code for response in report_responses] == [
                200,
                200,
            ]
            assert sorted(
                response.json()["data"]["photo_deleted"]
                for response in report_responses
            ) == [False, True]

        async with session_factory() as db:
            host_state = await db.get(User, host_id)
            moderated_photo = await db.get(Photo, moderation_photo_id)
            assert host_state is not None
            assert host_state.is_active is False
            assert host_state.session_revision == 1
            assert moderated_photo is not None
            assert moderated_photo.status in {"approved", "rejected"}
            assert await db.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(AuditLog.target_id == str(host_id))
            ) == 1
            assert await db.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(AuditLog.target_id == str(moderation_photo_id))
            ) == 1
            approval_outbox_count = await db.scalar(
                select(func.count())
                .select_from(PhotoEventOutbox)
                .where(
                    PhotoEventOutbox.photo_id == moderation_photo_id,
                    PhotoEventOutbox.work_type == "new_photo_approved",
                )
            )
            assert approval_outbox_count == (
                1 if moderated_photo.status == "approved" else 0
            )
            assert await db.scalar(
                select(func.count())
                .select_from(PhotoEventOutbox)
                .where(
                    PhotoEventOutbox.photo_id == report_photo_id,
                    PhotoEventOutbox.work_type == "delete_cloudinary_media",
                )
            ) == 1
            assert await db.scalar(
                select(func.count())
                .select_from(PhotoEventOutbox)
                .where(
                    PhotoEventOutbox.photo_id == report_photo_id,
                    PhotoEventOutbox.work_type == "photo_removed",
                )
            ) == 1
            assert await db.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(AuditLog.target_id.in_([str(value) for value in report_ids]))
            ) == 2
    finally:
        fastapi_app.dependency_overrides.pop(get_db, None)
        if seeded:
            async with session_factory() as db:
                await db.execute(
                    delete(AuditLog).where(
                        AuditLog.target_id.in_(
                            [
                                str(admin_id),
                                str(host_id),
                                str(moderation_photo_id),
                                *(str(report_id) for report_id in report_ids),
                            ]
                        )
                    )
                )
                await db.execute(
                    delete(PhotoEventOutbox).where(
                        PhotoEventOutbox.event_id == event_id
                    )
                )
                await db.execute(
                    delete(Report).where(Report.id.in_(report_ids))
                )
                await db.execute(delete(Photo).where(Photo.event_id == event_id))
                await db.execute(
                    delete(GuestSession).where(GuestSession.id == guest_id)
                )
                await db.execute(delete(Event).where(Event.id == event_id))
                await db.execute(
                    delete(User).where(User.id.in_([admin_id, host_id]))
                )
                await db.commit()
        await engine.dispose()
