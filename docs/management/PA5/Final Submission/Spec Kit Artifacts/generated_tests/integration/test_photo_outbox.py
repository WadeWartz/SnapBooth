"""Persistence, retry, lease recovery, and handler-separation tests for the outbox."""

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import fastapi_app
from app.models.photo import Photo
from app.models.photo_event_outbox import PhotoEventOutbox
from app.services.photo_outbox_service import (
    enqueue_event_unavailable,
    enqueue_notification,
    enqueue_photo_status_notification,
    process_outbox_once,
)


class FakeSocketServer:
    def __init__(self, *, fail_count: int = 0):
        self.fail_count = fail_count
        self.emitted: list[tuple[str, dict, str]] = []
        self.closed_rooms: list[str] = []

    async def emit(self, event_name: str, payload: dict, *, room: str):
        self.emitted.append((event_name, payload, room))
        if self.fail_count:
            self.fail_count -= 1
            raise RuntimeError("socket transport failed")

    async def close_room(self, room: str, *, namespace: str):
        self.closed_rooms.append(room)


class _SessionContext:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, _exc_type, _exc, _traceback):
        return False


class _ReusableSessionFactory:
    def __init__(self, session: AsyncSession):
        self.session = session

    def __call__(self):
        return _SessionContext(self.session)


def _session_factory(db_session: AsyncSession) -> _ReusableSessionFactory:
    return _ReusableSessionFactory(db_session)


def _photo(event, guest_session_id, *, photo_status="approved") -> Photo:
    return Photo(
        event_id=event.id,
        guest_session_id=guest_session_id,
        public_id=f"snapbooth/photos/{uuid.uuid4().hex}",
        uploader_name="Outbox Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumbnail.jpg",
        layout_type="single",
        status=photo_status,
        content_sha256=uuid.uuid4().hex + uuid.uuid4().hex[:32],
    )


@pytest.mark.asyncio
async def test_approved_notification_emits_only_committed_currently_visible_photo(
    db_session: AsyncSession,
    authorization_principals: dict,
):
    photo = _photo(
        authorization_principals["event"],
        authorization_principals["guest"].id,
    )
    db_session.add(photo)
    await db_session.flush()
    row = enqueue_photo_status_notification(
        db_session,
        photo=photo,
        previous_status=None,
        new_status="approved",
    )
    await db_session.commit()

    server = FakeSocketServer()
    attempted = await process_outbox_once(
        _session_factory(db_session),
        server,
    )

    assert attempted is True
    assert len(server.emitted) == 1
    event_name, payload, room = server.emitted[0]
    assert event_name == "new_photo_approved"
    assert room == f"event:{photo.event_id}"
    assert payload["notification_id"] == str(row.id)
    assert payload["photo"]["id"] == str(photo.id)
    persisted = await db_session.get(PhotoEventOutbox, row.id)
    await db_session.refresh(persisted)
    assert persisted.delivered_at is not None
    assert persisted.attempt_count == 0


@pytest.mark.asyncio
async def test_moderation_status_hook_enqueues_only_visibility_transitions(
    db_session: AsyncSession,
    authorization_principals: dict,
):
    event = authorization_principals["event"]
    guest = authorization_principals["guest"]
    pending = _photo(event, guest.id, photo_status="pending")
    approved = _photo(event, guest.id, photo_status="approved")
    db_session.add_all([pending, approved])
    await db_session.flush()

    approval = enqueue_photo_status_notification(
        db_session,
        photo=pending,
        previous_status="pending",
        new_status="approved",
    )
    removal = enqueue_photo_status_notification(
        db_session,
        photo=approved,
        previous_status="approved",
        new_status="hidden",
    )
    no_visibility_change = enqueue_photo_status_notification(
        db_session,
        photo=pending,
        previous_status="pending",
        new_status="rejected",
    )

    assert approval is not None
    assert approval.work_type == "new_photo_approved"
    assert removal is not None
    assert removal.work_type == "photo_removed"
    assert no_visibility_change is None
    assert await db_session.scalar(
        select(PhotoEventOutbox.id).where(
            PhotoEventOutbox.id == approval.id
        )
    ) == approval.id
    assert await db_session.scalar(
        select(PhotoEventOutbox.id).where(
            PhotoEventOutbox.id == removal.id
        )
    ) == removal.id
    await db_session.rollback()


@pytest.mark.asyncio
async def test_photo_removed_notifications_target_only_their_event_rooms(
    db_session: AsyncSession,
    authorization_principals: dict,
):
    first_event = authorization_principals["event"]
    second_event = authorization_principals["other_event"]
    first_photo = _photo(first_event, authorization_principals["guest"].id)
    second_photo = _photo(second_event, authorization_principals["other_guest"].id)
    db_session.add_all([first_photo, second_photo])
    await db_session.flush()
    enqueue_notification(
        db_session,
        event_id=first_event.id,
        photo_id=first_photo.id,
        work_type="photo_removed",
        payload={"photo_id": str(first_photo.id)},
    )
    enqueue_notification(
        db_session,
        event_id=second_event.id,
        photo_id=second_photo.id,
        work_type="photo_removed",
        payload={"photo_id": str(second_photo.id)},
    )
    await db_session.commit()

    server = FakeSocketServer()
    assert await process_outbox_once(_session_factory(db_session), server)
    assert await process_outbox_once(_session_factory(db_session), server)

    assert {
        (event_name, payload["event_id"], room)
        for event_name, payload, room in server.emitted
    } == {
        ("photo_removed", str(first_event.id), f"event:{first_event.id}"),
        ("photo_removed", str(second_event.id), f"event:{second_event.id}"),
    }


@pytest.mark.asyncio
async def test_notification_retry_recovers_expired_lease_and_keeps_stable_id(
    db_session: AsyncSession,
    authorization_principals: dict,
):
    event = authorization_principals["event"]
    row = enqueue_notification(
        db_session,
        event_id=event.id,
        work_type="event_unavailable",
        payload={"event_id": str(event.id)},
    )
    await db_session.commit()
    await db_session.refresh(row)
    stable_id = str(row.id)

    first_server = FakeSocketServer(fail_count=1)
    await process_outbox_once(_session_factory(db_session), first_server)
    failed = await db_session.get(PhotoEventOutbox, row.id)
    await db_session.refresh(failed)
    assert failed.attempt_count == 1
    assert failed.last_error == "RuntimeError"
    assert failed.lease_until is None

    failed.available_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    failed.lease_until = datetime.now(timezone.utc) - timedelta(seconds=1)
    await db_session.commit()

    restarted_server = FakeSocketServer()
    await process_outbox_once(_session_factory(db_session), restarted_server)
    delivered = await db_session.get(PhotoEventOutbox, row.id)
    await db_session.refresh(delivered)
    assert delivered.delivered_at is not None
    assert restarted_server.emitted[0][1]["notification_id"] == stable_id
    assert restarted_server.closed_rooms == [f"event:{event.id}"]


@pytest.mark.asyncio
async def test_hidden_photo_is_not_broadcast_and_cleanup_uses_separate_handler(
    db_session: AsyncSession,
    authorization_principals: dict,
):
    photo = _photo(
        authorization_principals["event"],
        authorization_principals["guest"].id,
        photo_status="hidden",
    )
    photo.status_before_hidden = "approved"
    db_session.add(photo)
    await db_session.flush()
    stale_notification = enqueue_notification(
        db_session,
        event_id=photo.event_id,
        photo_id=photo.id,
        work_type="new_photo_approved",
        payload={"photo_id": str(photo.id)},
    )
    cleanup = PhotoEventOutbox(
        event_id=photo.event_id,
        photo_id=photo.id,
        work_type="delete_cloudinary_media",
        payload={"public_id": photo.public_id},
        available_at=datetime.now(timezone.utc) + timedelta(seconds=5),
    )
    db_session.add(cleanup)
    await db_session.commit()

    server = FakeSocketServer()
    await process_outbox_once(_session_factory(db_session), server)
    assert server.emitted == []
    stale = await db_session.get(PhotoEventOutbox, stale_notification.id)
    await db_session.refresh(stale)
    assert stale.delivered_at

    cleanup.available_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    await db_session.commit()
    delete_media = AsyncMock(return_value={"result": "not found"})
    with patch(
        "app.services.cloudinary_service.delete_asset_image",
        new=delete_media,
    ):
        await process_outbox_once(_session_factory(db_session), server)
    delete_media.assert_awaited_once_with(photo.public_id)
    assert server.emitted == []
    cleanup_row = await db_session.get(PhotoEventOutbox, cleanup.id)
    await db_session.refresh(cleanup_row)
    assert cleanup_row.delivered_at


@pytest.mark.asyncio
@pytest.mark.parametrize("photo_status", ["pending", "rejected"])
async def test_non_approved_photo_notifications_are_not_emitted(
    db_session: AsyncSession,
    authorization_principals: dict,
    photo_status: str,
):
    photo = _photo(
        authorization_principals["event"],
        authorization_principals["guest"].id,
        photo_status=photo_status,
    )
    db_session.add(photo)
    await db_session.flush()
    enqueue_notification(
        db_session,
        event_id=photo.event_id,
        photo_id=photo.id,
        work_type="new_photo_approved",
        payload={"photo_id": str(photo.id)},
    )
    await db_session.commit()

    server = FakeSocketServer()
    assert await process_outbox_once(_session_factory(db_session), server)
    assert server.emitted == []


@pytest.mark.asyncio
async def test_event_invalidation_is_a_transactional_notification(
    db_session: AsyncSession,
    authorization_principals: dict,
):
    event = authorization_principals["event"]
    row = enqueue_event_unavailable(db_session, event_id=event.id)
    await db_session.commit()

    server = FakeSocketServer()
    await process_outbox_once(_session_factory(db_session), server)
    assert server.emitted == [
        (
            "event_unavailable",
            {
                "notification_id": str(row.id),
                "event_id": str(event.id),
            },
            f"event:{event.id}",
        )
    ]
    assert server.closed_rooms == [f"event:{event.id}"]


@pytest.mark.asyncio
async def test_outbox_worker_lifecycle_is_bound_to_fastapi_lifespan(
    monkeypatch: pytest.MonkeyPatch,
    db_session: AsyncSession,
):
    started = asyncio.Event()
    stopped = asyncio.Event()

    async def fake_worker(_session_factory, _socket_server):
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    monkeypatch.setattr("app.main.run_outbox_worker", fake_worker)
    fastapi_app.state.photo_outbox_session_factory = _session_factory(db_session)

    async with fastapi_app.router.lifespan_context(fastapi_app):
        await asyncio.wait_for(started.wait(), timeout=1)
        task = fastapi_app.state.photo_outbox_task
        assert not task.done()

    assert stopped.is_set()
    assert fastapi_app.state.photo_outbox_task.done()
