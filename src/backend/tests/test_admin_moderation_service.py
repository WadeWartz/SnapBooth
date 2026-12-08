import uuid
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.moderation import AuditLog
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.services import admin_moderation_service


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("current", "saved", "action", "expected", "outbox_type"),
    [
        ("pending", None, "approve", "approved", "new_photo_approved"),
        ("pending", None, "reject", "rejected", None),
        ("pending", None, "hide", "hidden", None),
        ("approved", None, "hide", "hidden", "photo_removed"),
        ("rejected", None, "hide", "hidden", None),
        ("hidden", "pending", "restore", "pending", None),
        ("hidden", "approved", "restore", "approved", "new_photo_approved"),
        ("hidden", "rejected", "restore", "rejected", None),
        ("hidden", "rejected", "approve", "approved", "new_photo_approved"),
    ],
)
async def test_photo_moderation_transitions_stage_audit_and_outbox(
    db_session,
    authorization_principals,
    current,
    saved,
    action,
    expected,
    outbox_type,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        id=uuid.uuid4(),
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Moderation Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumbnail.jpg",
        layout_type="single",
        status=current,
        status_before_hidden=saved,
    )
    db_session.add(photo)
    await db_session.flush()

    result = await admin_moderation_service.moderate_photo(
        db_session,
        photo_id=photo.id,
        admin=principals["admin"],
        action=action,
        ip_address="192.0.2.20",
    )

    assert result.status == expected
    assert photo.status == expected
    assert photo.status_before_hidden == (
        current if action == "hide" else None
    )
    audit = (
        await db_session.execute(
            select(AuditLog).where(AuditLog.target_id == str(photo.id))
        )
    ).scalar_one()
    assert audit.user_id == principals["admin"].id
    assert audit.target_type == "photo"
    assert audit.ip_address == "192.0.2.20"
    outbox = (
        await db_session.execute(
            select(PhotoEventOutbox).where(
                PhotoEventOutbox.photo_id == photo.id,
                PhotoEventOutbox.work_type.in_(
                    ["new_photo_approved", "photo_removed"]
                ),
            )
        )
    ).scalars().all()
    assert [row.work_type for row in outbox] == (
        [outbox_type] if outbox_type is not None else []
    )


@pytest.mark.asyncio
async def test_rejected_photo_cannot_be_reconsidered_directly(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Rejected Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumbnail.jpg",
        layout_type="single",
        status="rejected",
    )
    db_session.add(photo)
    await db_session.flush()

    with pytest.raises(HTTPException) as error:
        await admin_moderation_service.moderate_photo(
            db_session,
            photo_id=photo.id,
            admin=principals["admin"],
            action="approve",
            ip_address=None,
        )

    assert error.value.status_code == 409
    assert photo.status == "rejected"
    assert await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.target_id == str(photo.id))
    ) == 0
    assert await db_session.scalar(
        select(func.count())
        .select_from(PhotoEventOutbox)
        .where(PhotoEventOutbox.photo_id == photo.id)
    ) == 0


@pytest.mark.asyncio
async def test_deleted_photo_and_repeated_transition_are_rejected_without_duplicates(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Moderation Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumbnail.jpg",
        layout_type="single",
        status="pending",
    )
    deleted = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Deleted Guest",
        image_url="https://media.example.test/deleted.jpg",
        thumbnail_url="https://media.example.test/deleted-thumbnail.jpg",
        layout_type="single",
        status="approved",
        deleted_at=datetime.now(timezone.utc),
    )
    db_session.add_all([photo, deleted])
    await db_session.flush()

    await admin_moderation_service.moderate_photo(
        db_session,
        photo_id=photo.id,
        admin=principals["admin"],
        action="approve",
        ip_address=None,
    )
    with pytest.raises(HTTPException) as repeated:
        await admin_moderation_service.moderate_photo(
            db_session,
            photo_id=photo.id,
            admin=principals["admin"],
            action="approve",
            ip_address=None,
        )
    with pytest.raises(HTTPException) as deleted_error:
        await admin_moderation_service.moderate_photo(
            db_session,
            photo_id=deleted.id,
            admin=principals["admin"],
            action="hide",
            ip_address=None,
        )

    assert repeated.value.status_code == 409
    assert deleted_error.value.status_code == 404
    assert await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.target_id == str(photo.id))
    ) == 1
