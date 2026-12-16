import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError

from app.models.event import Event
from app.models.moderation import Report
from app.models.photo import Photo
from app.models.user import User
from app.services import admin_dashboard_service


def _event(host_id, *, status="active", deleted_at=None, created_at=None):
    return Event(
        host_id=host_id,
        title=f"Dashboard Event {uuid.uuid4().hex[:6]}",
        event_code=uuid.uuid4().hex[:8].upper(),
        qr_code_url="https://example.test/qr.png",
        status=status,
        allowed_layouts=["single"],
        deleted_at=deleted_at,
        created_at=created_at or datetime.now(timezone.utc),
    )


def _photo(event_id, guest_session_id, *, status="approved", deleted_at=None):
    return Photo(
        event_id=event_id,
        guest_session_id=guest_session_id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Dashboard Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumb.jpg",
        layout_type="single",
        status=status,
        deleted_at=deleted_at,
    )


@pytest.mark.asyncio
async def test_overview_counts_current_records_with_confirmed_eligibility(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    now = datetime.now(timezone.utc)
    suspended = User(
        email="dashboard-suspended@example.com",
        full_name="Suspended Host",
        role="host",
        is_active=False,
    )
    deleted_host = User(
        email="dashboard-deleted@example.com",
        full_name="Deleted Host",
        role="host",
        is_active=True,
        deleted_at=now,
    )
    db_session.add_all([suspended, deleted_host])
    await db_session.flush()

    active_event = _event(
        suspended.id,
        created_at=datetime(2026, 12, 9, tzinfo=timezone.utc),
    )
    locked_event = _event(suspended.id, status="locked")
    deleted_event = _event(
        suspended.id,
        deleted_at=now,
    )
    db_session.add_all([active_event, locked_event, deleted_event])
    await db_session.flush()

    photos = [
        _photo(active_event.id, principals["guest"].id, status="approved"),
        _photo(active_event.id, principals["guest"].id, status="pending"),
        _photo(active_event.id, principals["guest"].id, status="hidden"),
        _photo(
            active_event.id,
            principals["guest"].id,
            status="rejected",
            deleted_at=now,
        ),
    ]
    db_session.add_all(photos)
    await db_session.flush()
    db_session.add_all(
        [
            Report(
                photo=photos[0],
                reporter_name="Guest One",
                reason="Pending one",
                status="pending",
            ),
            Report(
                photo=photos[1],
                reporter_name="Guest Two",
                reason="Pending two",
                status="pending",
            ),
            Report(
                photo=photos[2],
                reporter_name="Guest Three",
                reason="Already reviewed",
                status="reviewed",
            ),
        ]
    )
    await db_session.flush()

    overview = await admin_dashboard_service.get_overview(db_session)

    assert overview.total_hosts == 3
    assert overview.live_events == 3
    assert overview.total_photos == 3
    assert overview.pending_reports == 2


@pytest.mark.asyncio
async def test_live_event_monitor_is_filtered_paginated_and_deterministic(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    await db_session.execute(
        update(Event).values(created_at=datetime(2020, 1, 1, tzinfo=timezone.utc))
    )
    created_at = datetime(2026, 12, 10, tzinfo=timezone.utc)
    newest = _event(
        principals["host"].id,
        created_at=created_at,
    )
    deleted = _event(
        principals["host"].id,
        deleted_at=datetime.now(timezone.utc),
        created_at=datetime(2026, 12, 11, tzinfo=timezone.utc),
    )
    inactive = _event(
        principals["host"].id,
        status="locked",
        created_at=datetime(2026, 12, 12, tzinfo=timezone.utc),
    )
    db_session.add_all([newest, deleted, inactive])
    await db_session.commit()

    page = await admin_dashboard_service.list_live_events(
        db_session,
        page=1,
        size=1,
    )

    assert page.total == 3
    assert len(page.items) == 1
    assert page.items[0].id == newest.id
    assert page.items[0].host_id == principals["host"].id
    assert page.items[0].host_full_name == principals["host"].full_name


@pytest.mark.asyncio
async def test_dashboard_returns_zero_counts_and_surfaces_query_errors(
    db_session,
    authorization_principals,
    monkeypatch,
):
    await db_session.commit()
    await db_session.execute(
        update(Event).values(status="archived", deleted_at=datetime.now(timezone.utc))
    )
    await db_session.execute(
        update(User)
        .where(User.role == "host")
        .values(deleted_at=datetime.now(timezone.utc))
    )
    await db_session.commit()

    overview = await admin_dashboard_service.get_overview(db_session)
    assert overview.total_hosts == 0
    assert overview.live_events == 0
    assert overview.total_photos == 0
    assert overview.pending_reports == 0

    async def fail_query(*args, **kwargs):
        raise SQLAlchemyError("database unavailable")

    monkeypatch.setattr(db_session, "execute", fail_query)
    with pytest.raises(SQLAlchemyError):
        await admin_dashboard_service.get_overview(db_session)
