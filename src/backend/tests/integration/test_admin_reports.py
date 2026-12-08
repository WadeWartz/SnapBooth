import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.moderation import AuditLog, Report
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.main import fastapi_app
from app.services.photo_outbox_service import _claim_next


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _reported_photo(principals):
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Reported Guest",
        image_url="https://media.example.test/reported.jpg",
        thumbnail_url="https://media.example.test/reported-thumb.jpg",
        layout_type="single",
        status="approved",
    )
    return photo


@pytest.mark.asyncio
async def test_accept_report_commits_report_photo_audit_and_outbox_together(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = _reported_photo(principals)
    reports = [
        Report(
            photo=photo,
            reporter_name=f"Guest {index}",
            reason="Reported content",
            status="pending",
        )
        for index in range(2)
    ]
    db_session.add_all(reports)
    await db_session.commit()
    first_report_id = str(reports[0].id)
    second_report_id = str(reports[1].id)
    photo_id = photo.id
    admin_headers = _auth(principals["admin_token"])
    session_factory = async_sessionmaker(
        bind=db_session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )
    assert await _claim_next(session_factory) is None

    committed = False
    post_commit_flushes = []

    def observe_commit(session):
        nonlocal committed
        committed = True

    def observe_flush(session, flush_context, instances):
        if committed and (session.new or session.dirty or session.deleted):
            post_commit_flushes.append(True)

    event.listen(db_session.sync_session, "after_commit", observe_commit)
    event.listen(db_session.sync_session, "before_flush", observe_flush)
    try:
        accepted = await async_client.post(
            f"/api/v1/admin/reports/{first_report_id}/resolve",
            headers=admin_headers,
            json={"decision": "accept"},
        )
    finally:
        event.remove(db_session.sync_session, "after_commit", observe_commit)
        event.remove(db_session.sync_session, "before_flush", observe_flush)

    assert accepted.status_code == 200
    assert accepted.json()["data"]["status"] == "reviewed"
    assert accepted.json()["data"]["photo_deleted"] is True
    assert post_commit_flushes == []
    assert await db_session.scalar(
        select(Report.status).where(Report.id == uuid.UUID(first_report_id))
    ) == "reviewed"
    assert await db_session.scalar(
        select(Photo.deleted_at).where(Photo.id == photo_id)
    ) is not None
    assert await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(
            AuditLog.target_type == "report",
            AuditLog.target_id == first_report_id,
        )
    ) == 1
    assert await db_session.scalar(
        select(func.count())
        .select_from(PhotoEventOutbox)
        .where(
            PhotoEventOutbox.photo_id == photo_id,
            PhotoEventOutbox.work_type == "delete_cloudinary_media",
        )
    ) == 1
    assert await db_session.scalar(
        select(func.count())
        .select_from(PhotoEventOutbox)
        .where(
            PhotoEventOutbox.photo_id == photo_id,
            PhotoEventOutbox.work_type == "photo_removed",
        )
    ) == 1
    assert await _claim_next(session_factory) is not None

    second = await async_client.post(
        f"/api/v1/admin/reports/{second_report_id}/resolve",
        headers=admin_headers,
        json={"decision": "accept"},
    )
    assert second.status_code == 200
    assert second.json()["data"]["photo_deleted"] is False
    duplicate = await async_client.post(
        f"/api/v1/admin/reports/{first_report_id}/resolve",
        headers=admin_headers,
        json={"decision": "accept"},
    )
    assert duplicate.status_code == 409
    assert await db_session.scalar(
        select(func.count())
        .select_from(PhotoEventOutbox)
        .where(
            PhotoEventOutbox.photo_id == photo_id,
            PhotoEventOutbox.work_type == "delete_cloudinary_media",
        )
    ) == 1


@pytest.mark.asyncio
async def test_dismiss_report_updates_report_without_changing_photo(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = _reported_photo(principals)
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Incorrect report",
        status="pending",
    )
    db_session.add(report)
    await db_session.commit()
    report_id = str(report.id)
    photo_id = photo.id

    dismissed = await async_client.post(
        f"/api/v1/admin/reports/{report_id}/resolve",
        headers=_auth(principals["admin_token"]),
        json={"decision": "dismiss"},
    )

    assert dismissed.status_code == 200
    assert dismissed.json()["data"]["status"] == "dismissed"
    assert dismissed.json()["data"]["photo_deleted"] is False
    assert await db_session.scalar(
        select(Photo.deleted_at).where(Photo.id == photo_id)
    ) is None
    assert await db_session.scalar(
        select(func.count())
        .select_from(PhotoEventOutbox)
        .where(PhotoEventOutbox.photo_id == photo_id)
    ) == 0


@pytest.mark.asyncio
async def test_report_resolution_rolls_back_when_deletion_fails_before_commit(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
    monkeypatch,
):
    from app.services import photo_service

    principals = authorization_principals
    await db_session.commit()
    photo = _reported_photo(principals)
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Reported content",
        status="pending",
    )
    db_session.add(report)
    await db_session.commit()
    report_id = str(report.id)
    photo_id = photo.id

    async def fail_before_delete(session, photo_id_arg, admin):
        assert await session.scalar(
            select(Report.status).where(Report.id == uuid.UUID(report_id))
        ) == "reviewed"
        raise RuntimeError("Injected failure before takedown")

    monkeypatch.setattr(photo_service, "delete_photo", fail_before_delete)
    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as error_client:
        response = await error_client.post(
            f"/api/v1/admin/reports/{report_id}/resolve",
            headers=_auth(principals["admin_token"]),
            json={"decision": "accept"},
        )

    assert response.status_code == 500
    assert "Injected failure" not in response.text
    await db_session.rollback()
    assert await db_session.scalar(
        select(Report.status).where(Report.id == uuid.UUID(report_id))
    ) == "pending"
    assert await db_session.scalar(
        select(Photo.deleted_at).where(Photo.id == photo_id)
    ) is None
    assert await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.target_id == report_id)
    ) == 0


@pytest.mark.asyncio
async def test_report_and_photo_roll_back_when_audit_flush_fails(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = _reported_photo(principals)
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Reported content",
        status="pending",
    )
    db_session.add(report)
    await db_session.commit()
    report_id = str(report.id)
    photo_id = photo.id

    def fail_audit_flush(session, flush_context, instances):
        if any(isinstance(instance, AuditLog) for instance in session.new):
            raise SQLAlchemyError("Injected AuditLog failure")

    event.listen(db_session.sync_session, "before_flush", fail_audit_flush)
    try:
        async with AsyncClient(
            transport=ASGITransport(app=fastapi_app, raise_app_exceptions=False),
            base_url="http://testserver",
        ) as error_client:
            response = await error_client.post(
                f"/api/v1/admin/reports/{report_id}/resolve",
                headers=_auth(principals["admin_token"]),
                json={"decision": "accept"},
            )
    finally:
        event.remove(db_session.sync_session, "before_flush", fail_audit_flush)

    assert response.status_code == 500
    assert "Injected AuditLog failure" not in response.text
    await db_session.rollback()
    assert await db_session.scalar(
        select(Report.status).where(Report.id == uuid.UUID(report_id))
    ) == "pending"
    assert await db_session.scalar(
        select(Photo.deleted_at).where(Photo.id == photo_id)
    ) is None


@pytest.mark.asyncio
async def test_report_resolution_rolls_back_when_internal_commit_fails(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
    monkeypatch,
):
    principals = authorization_principals
    await db_session.commit()
    photo = _reported_photo(principals)
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Reported content",
        status="pending",
    )
    db_session.add(report)
    await db_session.commit()
    report_id = str(report.id)
    photo_id = photo.id
    original_commit = db_session.commit

    async def fail_commit():
        raise SQLAlchemyError("Injected commit failure")

    monkeypatch.setattr(db_session, "commit", fail_commit)
    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as error_client:
        response = await error_client.post(
            f"/api/v1/admin/reports/{report_id}/resolve",
            headers=_auth(principals["admin_token"]),
            json={"decision": "accept"},
        )
    monkeypatch.setattr(db_session, "commit", original_commit)

    assert response.status_code == 500
    assert "Injected commit failure" not in response.text
    await db_session.rollback()
    assert await db_session.scalar(
        select(Report.status).where(Report.id == uuid.UUID(report_id))
    ) == "pending"
    assert await db_session.scalar(
        select(Photo.deleted_at).where(Photo.id == photo_id)
    ) is None
    assert await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.target_id == report_id)
    ) == 0
