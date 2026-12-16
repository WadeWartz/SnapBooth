import uuid
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.moderation import AuditLog, Report
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.services import admin_moderation_service, photo_service


def _report(principals, *, deleted=False):
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Reported Guest",
        image_url="https://media.example.test/reported.jpg",
        thumbnail_url="https://media.example.test/reported-thumb.jpg",
        layout_type="single",
        status="approved",
        deleted_at=datetime.now(timezone.utc) if deleted else None,
    )
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Reported content",
        status="pending",
    )
    return photo, report


@pytest.mark.asyncio
async def test_accept_report_stages_same_session_and_uses_existing_takedown(
    db_session,
    authorization_principals,
    monkeypatch,
):
    principals = authorization_principals
    await db_session.commit()
    photo, report = _report(principals)
    db_session.add(report)
    await db_session.flush()
    report_id = report.id
    photo_id = photo.id
    observed = {}

    async def delete_photo(session, photo_id_arg, admin):
        observed["session"] = session
        observed["photo_id"] = photo_id_arg
        observed["admin"] = admin
        assert await session.scalar(
            select(Report.status).where(Report.id == report_id)
        ) == "reviewed"
        assert await session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(AuditLog.target_id == str(report_id))
        ) == 1
        await session.commit()
        return photo, True, "accepted"

    monkeypatch.setattr(photo_service, "delete_photo", delete_photo)
    result = await admin_moderation_service.resolve_report(
        db_session,
        report_id=report_id,
        admin=principals["admin"],
        decision="accept",
        ip_address="192.0.2.30",
    )

    assert observed == {
        "session": db_session,
        "photo_id": photo_id,
        "admin": principals["admin"],
    }
    assert result.status == "reviewed"
    assert result.photo_deleted is True
    assert report.status == "reviewed"
    assert photo.deleted_at is None


@pytest.mark.asyncio
async def test_dismiss_report_does_not_call_photo_takedown(
    db_session,
    authorization_principals,
    monkeypatch,
):
    principals = authorization_principals
    await db_session.commit()
    photo, report = _report(principals)
    db_session.add(report)
    await db_session.flush()
    report_id = report.id
    photo_id = photo.id

    async def unexpected_delete(*args, **kwargs):
        raise AssertionError("dismissal must not call Photo takedown")

    monkeypatch.setattr(photo_service, "delete_photo", unexpected_delete)
    result = await admin_moderation_service.resolve_report(
        db_session,
        report_id=report_id,
        admin=principals["admin"],
        decision="dismiss",
        ip_address=None,
    )

    assert result.status == "dismissed"
    assert result.photo_deleted is False
    assert report.status == "dismissed"
    assert report.resolved_at is not None
    assert photo.deleted_at is None
    assert await db_session.scalar(
        select(func.count())
        .select_from(PhotoEventOutbox)
        .where(PhotoEventOutbox.photo_id == photo_id)
    ) == 0


@pytest.mark.asyncio
async def test_accept_already_deleted_photo_does_not_duplicate_takedown(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo, report = _report(principals, deleted=True)
    db_session.add(report)
    await db_session.flush()
    report_id = report.id
    photo_id = photo.id

    result = await admin_moderation_service.resolve_report(
        db_session,
        report_id=report_id,
        admin=principals["admin"],
        decision="accept",
        ip_address=None,
    )

    assert result.status == "reviewed"
    assert result.photo_deleted is False
    assert report.status == "reviewed"
    assert report.resolved_at is not None
    assert await db_session.scalar(
        select(func.count())
        .select_from(PhotoEventOutbox)
        .where(
            PhotoEventOutbox.photo_id == photo_id,
            PhotoEventOutbox.work_type == "delete_cloudinary_media",
        )
    ) == 0


@pytest.mark.asyncio
async def test_report_resolution_is_terminal_and_does_not_duplicate_audit(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo, report = _report(principals)
    db_session.add(report)
    await db_session.flush()
    report_id = report.id

    await admin_moderation_service.resolve_report(
        db_session,
        report_id=report_id,
        admin=principals["admin"],
        decision="dismiss",
        ip_address=None,
    )
    await db_session.commit()

    with pytest.raises(HTTPException) as repeated:
        await admin_moderation_service.resolve_report(
            db_session,
            report_id=report_id,
            admin=principals["admin"],
            decision="accept",
            ip_address=None,
        )

    assert repeated.value.status_code == 409
    assert await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.target_id == str(report_id))
    ) == 1
