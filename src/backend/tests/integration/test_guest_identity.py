import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_ephemeral_guest_fallback_and_nickname_update(async_client: AsyncClient):
    """US3: Verify zero-registration guest token issuance, fallback nickname, and mid-session update."""
    # 1. Join without nickname -> auto-generates fallback nickname
    anon_resp = await async_client.post(
        "/api/v1/auth/guest",
        json={"event_id": "SNAP99"},
    )
    assert anon_resp.status_code == 201
    anon_data = anon_resp.json()["data"]
    guest_info = anon_data["guest"]
    assert guest_info["event_id"] == "SNAP99"
    assert guest_info["role"] == "guest"
    assert "_" in guest_info["nickname"]
    original_guest_id = guest_info["guest_id"]
    guest_token = anon_data["access_token"]

    # 2. Update nickname during active session
    update_resp = await async_client.patch(
        "/api/v1/auth/guest/nickname",
        headers={"Authorization": f"Bearer {guest_token}"},
        json={"nickname": "Minh_Wedding_Guest"},
    )
    assert update_resp.status_code == 200
    updated_guest = update_resp.json()["data"]["guest"]
    assert updated_guest["guest_id"] == original_guest_id
    assert updated_guest["event_id"] == "SNAP99"
    assert updated_guest["nickname"] == "Minh_Wedding_Guest"


@pytest.mark.asyncio
async def test_guest_session_persists_when_event_exists(
    async_client: AsyncClient,
    db_session,
):
    """Verify GuestSession is persisted in DB when target Event exists and updated on nickname change."""
    import uuid
    from sqlalchemy import select
    from app.models.event import Event
    from app.models.guest_session import GuestSession
    from app.models.user import User
    from app.core.security import hash_password

    host = User(
        email="eventhost@example.com",
        hashed_password=hash_password("HostPassword!123"),
        full_name="Event Host",
        role="host",
        is_active=True,
    )
    db_session.add(host)
    await db_session.flush()

    event = Event(
        host_id=host.id,
        title="Wedding Party",
        event_code="WED2026",
        qr_code_url="https://res.cloudinary.com/demo/image/upload/v1/qr.png",
        status="active",
    )
    db_session.add(event)
    await db_session.commit()

    join_resp = await async_client.post(
        "/api/v1/auth/guest",
        json={"event_id": "WED2026", "nickname": "InitialNick"},
    )
    assert join_resp.status_code == 201
    guest_data = join_resp.json()["data"]
    guest_uuid = uuid.UUID(guest_data["guest"]["guest_id"])

    res = await db_session.execute(select(GuestSession).where(GuestSession.id == guest_uuid))
    session_row = res.scalar_one_or_none()
    assert session_row is not None
    assert session_row.event_id == event.id
    assert session_row.display_name == "InitialNick"

    patch_resp = await async_client.patch(
        "/api/v1/auth/guest/nickname",
        headers={"Authorization": f"Bearer {guest_data['access_token']}"},
        json={"nickname": "UpdatedNick"},
    )
    assert patch_resp.status_code == 200
    await db_session.refresh(session_row)
    assert session_row.display_name == "UpdatedNick"
