"""Socket.IO credential, Event room, and subscription lifecycle tests."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.security import create_jwt_token
from app.main import asgi_app as socket_app
from app.models.event import Event
from app.models.photo import Photo
from app.realtime import photo_socket


@pytest.mark.asyncio
async def test_socketio_asgi_wrapper_forwards_fastapi_http_routes():
    async with AsyncClient(
        transport=ASGITransport(app=socket_app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "healthy"


@pytest.fixture()
def fake_socket_transport(monkeypatch: pytest.MonkeyPatch):
    sessions: dict[str, dict] = {}
    rooms: dict[str, set[str]] = {}

    async def save_session(sid: str, session: dict):
        sessions[sid] = dict(session)

    async def get_session(sid: str):
        return dict(sessions[sid])

    async def enter_room(sid: str, room: str, namespace: str = "/"):
        rooms.setdefault(sid, set()).add(room)

    async def leave_room(sid: str, room: str, namespace: str = "/"):
        rooms.setdefault(sid, set()).discard(room)

    monkeypatch.setattr(photo_socket.sio, "save_session", save_session)
    monkeypatch.setattr(photo_socket.sio, "get_session", get_session)
    monkeypatch.setattr(photo_socket.sio, "enter_room", enter_room)
    monkeypatch.setattr(photo_socket.sio, "leave_room", leave_room)
    return sessions, rooms


@pytest.mark.asyncio
async def test_guest_and_owner_host_join_only_their_derived_event_rooms(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    fake_socket_transport,
    monkeypatch: pytest.MonkeyPatch,
):
    factory = async_sessionmaker(
        bind=db_session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    await db_session.commit()
    monkeypatch.setattr(photo_socket, "AsyncSessionLocal", factory)
    principals = authorization_principals
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"snapbooth/photos/{uuid.uuid4().hex}",
        uploader_name="Guest One",
        image_url="https://media.example.test/photo.png",
        thumbnail_url="https://media.example.test/photo-thumb.png",
        layout_type="single",
        status="approved",
    )
    db_session.add(photo)
    await db_session.commit()

    assert await photo_socket.connect(
        "guest-sid",
        {},
        {"token": principals["guest_token"]},
    ) is True
    guest_join = await photo_socket.join_event(
        "guest-sid",
        {
            "event_id": str(principals["event"].id),
            "room": f"event:{principals['other_event'].id}",
        },
    )
    assert guest_join == {
        "success": True,
        "event_id": str(principals["event"].id),
    }

    sessions, rooms = fake_socket_transport
    assert rooms["guest-sid"] == {f"event:{principals['event'].id}"}
    assert sessions["guest-sid"]["joined_event_id"] == str(principals["event"].id)

    cross_event = await photo_socket.join_event(
        "guest-sid",
        {"event_id": str(principals["other_event"].id)},
    )
    assert cross_event["success"] is False
    assert rooms["guest-sid"] == {f"event:{principals['event'].id}"}

    assert await photo_socket.connect(
        "host-sid",
        {},
        {"token": principals["host_token"]},
    ) is True
    host_join = await photo_socket.join_event(
        "host-sid",
        {"event_id": str(principals["event"].id)},
    )
    assert host_join["success"] is True

    assert await photo_socket.connect(
        "other-host-sid",
        {},
        {"token": principals["other_host_token"]},
    ) is True
    wrong_host_join = await photo_socket.join_event(
        "other-host-sid",
        {"event_id": str(principals["event"].id)},
    )
    assert wrong_host_join["success"] is False
    assert rooms.get("other-host-sid", set()) == set()

    assert await photo_socket.leave_event("guest-sid") == {"success": True}
    assert rooms["guest-sid"] == set()
    sessions["guest-sid"]["joined_event_id"] = str(principals["event"].id)
    await photo_socket.disconnect("guest-sid")
    assert rooms["guest-sid"] == set()

    assert await photo_socket.connect(
        "guest-reconnected",
        {},
        {"token": principals["guest_token"]},
    ) is True
    rejoined = await photo_socket.join_event(
        "guest-reconnected",
        {"event_id": str(principals["event"].id)},
    )
    assert rejoined["success"] is True
    resync = await async_client.get(
        f"/api/v1/photos/event/{principals['event'].id}",
        headers={"Authorization": f"Bearer {principals['guest_token']}"},
    )
    assert resync.status_code == 200
    assert [item["id"] for item in resync.json()["data"]] == [str(photo.id)]


@pytest.mark.asyncio
async def test_socket_rejects_invalid_expired_admin_and_non_accepting_event(
    db_session: AsyncSession,
    authorization_principals: dict,
    fake_socket_transport,
    monkeypatch: pytest.MonkeyPatch,
):
    factory = async_sessionmaker(
        bind=db_session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    await db_session.commit()
    monkeypatch.setattr(photo_socket, "AsyncSessionLocal", factory)

    assert await photo_socket.connect("bad", {}, None) is False
    assert await photo_socket.connect("invalid", {}, {"token": "not-a-token"}) is False
    assert await photo_socket.connect(
        "admin",
        {},
        {"token": authorization_principals["admin_token"]},
    ) is False

    expired = create_jwt_token(
        subject=str(authorization_principals["guest"].id),
        role="guest",
        token_type="guest",
        expires_delta=timedelta(seconds=-1),
        extra_claims={
            "event_id": str(authorization_principals["event"].id),
            "nickname": "Expired",
        },
    )
    assert await photo_socket.connect(
        "expired",
        {},
        {"token": expired},
    ) is False

    event: Event = authorization_principals["event"]
    event.status = "locked"
    await db_session.commit()
    assert await photo_socket.connect(
        "locked-guest",
        {},
        {"token": authorization_principals["guest_token"]},
    ) is True
    rejected = await photo_socket.join_event(
        "locked-guest",
        {"event_id": str(event.id)},
    )
    assert rejected["success"] is False

    event.status = "active"
    event.deleted_at = datetime.now(timezone.utc)
    await db_session.commit()
    deleted = await photo_socket.join_event(
        "locked-guest",
        {"event_id": str(event.id)},
    )
    assert deleted["success"] is False
