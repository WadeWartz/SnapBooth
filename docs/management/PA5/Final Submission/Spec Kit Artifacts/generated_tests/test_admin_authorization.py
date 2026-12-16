from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_jwt_token
from app.models.user import User


def _token(user: User, role: str, *, expires_delta: timedelta) -> str:
    return create_jwt_token(
        subject=str(user.id),
        role=role,
        token_type="access",
        expires_delta=expires_delta,
    )


@pytest.mark.asyncio
async def test_admin_check_requires_a_current_active_admin(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    principals = authorization_principals
    url = "/api/v1/users/admin-check"
    await db_session.commit()
    admin_email = principals["admin"].email
    expired_admin_token = _token(
        principals["admin"],
        "admin",
        expires_delta=timedelta(seconds=-1),
    )

    responses = [
        await async_client.get(url),
        await async_client.get(url, headers={"Authorization": "Bearer invalid"}),
        await async_client.get(
            url,
            headers={"Authorization": f"Bearer {expired_admin_token}"},
        ),
        await async_client.get(
            url,
            headers={"Authorization": f"Bearer {principals['guest_token']}"},
        ),
        await async_client.get(
            url,
            headers={"Authorization": f"Bearer {principals['host_token']}"},
        ),
        await async_client.get(
            url,
            headers={
                "Authorization": f"Bearer {principals['inactive_admin_token']}"
            },
        ),
        await async_client.get(
            url,
            headers={
                "Authorization": f"Bearer {principals['deleted_admin_token']}"
            },
        ),
    ]

    assert [response.status_code for response in responses] == [
        401,
        401,
        401,
        403,
        403,
        403,
        401,
    ]
    assert all(response.json()["success"] is False for response in responses)
    assert all(admin_email not in response.text for response in responses)


@pytest.mark.asyncio
async def test_admin_authorization_uses_persisted_role_not_token_role(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    principals = authorization_principals
    url = "/api/v1/users/admin-check"
    await db_session.commit()
    host_id = principals["host"].id
    admin_id = principals["admin"].id
    spoofed_host_token = _token(
        principals["host"],
        "admin",
        expires_delta=timedelta(hours=1),
    )
    demoted_admin_token = _token(
        principals["admin"],
        "host",
        expires_delta=timedelta(hours=1),
    )
    admin_token = principals["admin_token"]
    host_token = principals["host_token"]

    promoted_host = await async_client.get(
        url,
        headers={"Authorization": f"Bearer {spoofed_host_token}"},
    )
    assert promoted_host.status_code == 403

    persisted_admin = await async_client.get(
        url,
        headers={"Authorization": f"Bearer {demoted_admin_token}"},
    )
    assert persisted_admin.status_code == 200

    await db_session.execute(
        update(User).where(User.id == admin_id).values(role="host")
    )
    await db_session.commit()
    demoted = await async_client.get(
        url,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert demoted.status_code == 403

    await db_session.execute(
        update(User).where(User.id == host_id).values(role="admin")
    )
    await db_session.commit()
    promoted = await async_client.get(
        url,
        headers={"Authorization": f"Bearer {host_token}"},
    )
    assert promoted.status_code == 200


@pytest.mark.asyncio
async def test_public_registration_cannot_create_an_admin(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "attempt-admin@example.com",
            "password": "StrongPassword!123",
            "full_name": "Attempted Admin",
            "terms_accepted": True,
            "role": "admin",
        },
    )

    assert response.status_code == 201
    assert response.json()["data"]["user"]["role"] == "host"
    result = await db_session.execute(
        select(User).where(User.email == "attempt-admin@example.com")
    )
    assert result.scalar_one().role == "host"
