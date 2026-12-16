import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.models.event import Event
from app.models.moderation import AuditLog
from app.models.photo import Photo


@pytest.mark.asyncio
async def test_admin_host_lifecycle_revokes_old_tokens_and_preserves_guest_access(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    event_id = principals["event"].id
    photo = Photo(
        event_id=event_id,
        guest_session_id=principals["guest"].id,
        public_id="host-governance/photo",
        uploader_name="Governance Guest",
        image_url="https://media.example.test/governance.jpg",
        thumbnail_url="https://media.example.test/governance-thumb.jpg",
        layout_type="single",
        status="approved",
    )
    db_session.add(photo)
    await db_session.commit()
    photo_id = photo.id

    registration = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "governed-host@example.com",
            "password": "StrongPassword!123",
            "full_name": "Governed Host",
            "terms_accepted": True,
        },
    )
    assert registration.status_code == 201
    issued = registration.json()["data"]
    old_access_token = issued["access_token"]
    old_refresh_token = issued["refresh_token"]
    host_id = issued["user"]["id"]
    admin_headers = {
        "Authorization": f"Bearer {principals['admin_token']}",
    }

    host_list = await async_client.get(
        "/api/v1/admin/hosts?status=active&search=governed&page=1&size=10",
        headers=admin_headers,
    )
    assert host_list.status_code == 200
    assert host_list.json()["data"]["total"] == 1
    listed_host = host_list.json()["data"]["items"][0]
    assert listed_host["id"] == host_id
    assert "hashed_password" not in listed_host

    suspended = await async_client.post(
        f"/api/v1/admin/hosts/{host_id}/suspend",
        headers=admin_headers,
        json={"reason": "Policy violation"},
    )
    assert suspended.status_code == 200
    assert suspended.json()["data"]["status"] == "banned"

    repeated_suspension = await async_client.post(
        f"/api/v1/admin/hosts/{host_id}/suspend",
        headers=admin_headers,
        json={"reason": "Policy violation"},
    )
    assert repeated_suspension.status_code == 409

    old_access = {"Authorization": f"Bearer {old_access_token}"}
    old_profile = await async_client.get("/api/v1/users/me", headers=old_access)
    old_refresh = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )
    suspended_login = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "governed-host@example.com",
            "password": "StrongPassword!123",
        },
    )
    assert old_profile.status_code == 403
    assert old_refresh.status_code == 403
    assert suspended_login.status_code == 403
    suspended_host_album = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers=old_access,
    )
    assert suspended_host_album.status_code == 403

    reactivated = await async_client.post(
        f"/api/v1/admin/hosts/{host_id}/reactivate",
        headers=admin_headers,
    )
    assert reactivated.status_code == 200
    assert reactivated.json()["data"]["status"] == "active"
    repeated_reactivation = await async_client.post(
        f"/api/v1/admin/hosts/{host_id}/reactivate",
        headers=admin_headers,
    )
    assert repeated_reactivation.status_code == 409

    assert (
        await async_client.get("/api/v1/users/me", headers=old_access)
    ).status_code == 401
    assert (
        await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh_token},
        )
    ).status_code == 401

    new_login = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "governed-host@example.com",
            "password": "StrongPassword!123",
        },
    )
    assert new_login.status_code == 200
    new_access = {
        "Authorization": f"Bearer {new_login.json()['data']['access_token']}",
    }
    assert (
        await async_client.get("/api/v1/users/me", headers=new_access)
    ).status_code == 200

    guest_album = await async_client.get(
        f"/api/v1/photos/event/{event_id}",
        headers={
            "Authorization": f"Bearer {principals['guest_token']}",
        },
    )
    assert guest_album.status_code == 200
    assert guest_album.json()["data"][0]["id"] == str(photo_id)
    event_status = await db_session.scalar(
        select(Event.status).where(Event.id == event_id)
    )
    assert event_status == "active"
    photo_state = (
        await db_session.execute(
            select(Photo.status, Photo.deleted_at).where(Photo.id == photo_id)
        )
    ).one()
    assert photo_state.status == "approved"
    assert photo_state.deleted_at is None
    audit_actions = await db_session.scalars(
        select(AuditLog.action).where(AuditLog.target_id == host_id)
    )
    assert set(audit_actions.all()) == {"host_suspended", "host_reactivated"}


@pytest.mark.asyncio
async def test_admin_host_routes_reject_missing_and_non_admin_callers(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()

    missing = await async_client.get("/api/v1/admin/hosts")
    host = await async_client.get(
        "/api/v1/admin/hosts",
        headers={"Authorization": f"Bearer {principals['host_token']}"},
    )
    guest = await async_client.get(
        "/api/v1/admin/hosts",
        headers={"Authorization": f"Bearer {principals['guest_token']}"},
    )
    assert missing.status_code == 401
    assert host.status_code == 403
    assert guest.status_code == 403
