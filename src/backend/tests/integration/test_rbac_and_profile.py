import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User


@pytest.mark.asyncio
async def test_profile_management_and_cloudinary_validation(async_client: AsyncClient):
    """US2: Host can view/update profile with valid Cloudinary URL and change password."""
    reg_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "profilehost@example.com",
            "password": "InitialPassword!123",
            "full_name": "Initial Name",
            "terms_accepted": True,
        },
    )
    access_token = reg_resp.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # 1. Get current profile
    me_resp = await async_client.get("/api/v1/users/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["data"]["email"] == "profilehost@example.com"

    # 2. Reject non-Cloudinary avatar URL (Zero Local File Storage policy)
    bad_avatar_resp = await async_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"avatar_url": "http://localhost:8000/uploads/local_avatar.png"},
    )
    assert bad_avatar_resp.status_code == 422

    # 3. Accept valid Cloudinary HTTPS URL and update name
    good_update_resp = await async_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={
            "full_name": "Updated Host Name",
            "avatar_url": "https://res.cloudinary.com/snapbooth/image/upload/v1/avatars/host.png",
            "contact_info": "0912345678",
        },
    )
    assert good_update_resp.status_code == 200
    updated_data = good_update_resp.json()["data"]
    assert updated_data["full_name"] == "Updated Host Name"
    assert updated_data["avatar_url"].startswith("https://res.cloudinary.com/")

    # 4. Change password (wrong current password fails)
    wrong_pw_resp = await async_client.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        json={
            "current_password": "WrongPassword!000",
            "new_password": "NewStrongPassword#456",
            "confirm_password": "NewStrongPassword#456",
        },
    )
    assert wrong_pw_resp.status_code == 400

    # 5. Change password (valid current password succeeds)
    ok_pw_resp = await async_client.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        json={
            "current_password": "InitialPassword!123",
            "new_password": "NewStrongPassword#456",
            "confirm_password": "NewStrongPassword#456",
        },
    )
    assert ok_pw_resp.status_code == 200

    # 6. Verify old password fails and new password succeeds on login
    old_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "profilehost@example.com", "password": "InitialPassword!123"},
    )
    assert old_login.status_code == 401

    new_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "profilehost@example.com", "password": "NewStrongPassword#456"},
    )
    assert new_login.status_code == 200


@pytest.mark.asyncio
async def test_role_based_access_control_enforcement(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    """US2: Verify strict role isolation between Host, Guest, and Admin."""
    # Create Host
    host_reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "rbac_host@example.com",
            "password": "HostPassword!123",
            "full_name": "RBAC Host",
            "terms_accepted": True,
        },
    )
    host_token = host_reg.json()["data"]["access_token"]

    # Create Guest
    guest_resp = await async_client.post(
        "/api/v1/auth/guest",
        json={"event_id": "EVT-100", "nickname": "PartyGuest"},
    )
    guest_token = guest_resp.json()["data"]["access_token"]

    # Seed Admin in database
    admin_user = User(
        email="admin@snapbooth.com",
        hashed_password=hash_password("AdminPassword!123"),
        full_name="Platform Admin",
        role="admin",
        oauth_provider="local",
        is_active=True,
    )
    db_session.add(admin_user)
    await db_session.commit()

    admin_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@snapbooth.com", "password": "AdminPassword!123"},
    )
    admin_token = admin_login.json()["data"]["access_token"]

    # Host accessing Admin route -> 403 Forbidden
    host_admin_try = await async_client.get(
        "/api/v1/users/admin-check",
        headers={"Authorization": f"Bearer {host_token}"},
    )
    assert host_admin_try.status_code == 403

    # Guest accessing Host route (/users/me) -> 403 Forbidden
    guest_host_try = await async_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {guest_token}"},
    )
    assert guest_host_try.status_code == 403

    # Admin accessing Admin route -> 200 OK
    admin_ok = await async_client.get(
        "/api/v1/users/admin-check",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_ok.status_code == 200
    assert admin_ok.json()["data"]["role"] == "admin"
