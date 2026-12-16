import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_jwt_token
from app.models.user import User


@pytest.mark.asyncio
async def test_host_registration_and_email_normalization(async_client: AsyncClient):
    """US1: Register a Host with mixed-case email and verify normalization & duplicate protection."""
    resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "  HostUser@SnapBooth.COM ",
            "password": "SecurePassword#2026",
            "full_name": "Phạm Nguyễn Thanh Tùng",
            "contact_info": "0901234567",
            "terms_accepted": True,
        },
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["user"]["email"] == "hostuser@snapbooth.com"
    assert data["user"]["role"] == "host"
    assert data["user"]["is_active"] is True

    # Attempt duplicate registration with different casing
    dup_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "hostuser@snapbooth.com",
            "password": "SecurePassword#2026",
            "full_name": "Duplicate Host",
            "terms_accepted": True,
        },
    )
    assert dup_resp.status_code == 400
    assert "already registered" in dup_resp.json()["message"]


@pytest.mark.asyncio
async def test_registration_rejects_weak_password_or_unaccepted_terms(async_client: AsyncClient):
    """US1: Verify password complexity (min 8 chars, digit, symbol) and terms consent."""
    # Missing special character
    no_symbol_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak1@example.com",
            "password": "Password1234",
            "full_name": "Weak One",
            "terms_accepted": True,
        },
    )
    assert no_symbol_resp.status_code == 422

    # Missing digit
    no_digit_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak2@example.com",
            "password": "Password!@#$",
            "full_name": "Weak Two",
            "terms_accepted": True,
        },
    )
    assert no_digit_resp.status_code == 422

    # Terms not accepted
    no_terms_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "noterms@example.com",
            "password": "StrongPassword!123",
            "full_name": "No Terms",
            "terms_accepted": False,
        },
    )
    assert no_terms_resp.status_code == 400


@pytest.mark.asyncio
async def test_login_remember_me_and_token_refresh(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    """US1: Verify standard login, Remember Me extended refresh token, refresh flow, and suspended account check."""
    await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "loginhost@example.com",
            "password": "StrongPassword!123",
            "full_name": "Login Host",
            "terms_accepted": True,
        },
    )

    # Standard login (remember_me=False -> 7 days)
    std_login = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "loginhost@example.com",
            "password": "StrongPassword!123",
            "remember_me": False,
        },
    )
    assert std_login.status_code == 200
    std_refresh = std_login.json()["data"]["refresh_token"]
    std_claims = decode_jwt_token(std_refresh)

    # Remember Me login (remember_me=True -> 30 days)
    rem_login = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "loginhost@example.com",
            "password": "StrongPassword!123",
            "remember_me": True,
        },
    )
    assert rem_login.status_code == 200
    rem_refresh = rem_login.json()["data"]["refresh_token"]
    rem_claims = decode_jwt_token(rem_refresh)

    assert (rem_claims["exp"] - rem_claims["iat"]) > (std_claims["exp"] - std_claims["iat"])

    # Refresh access token
    refresh_resp = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rem_refresh},
    )
    assert refresh_resp.status_code == 200
    assert "access_token" in refresh_resp.json()["data"]

    # Suspend user and confirm login & refresh are blocked with 403
    result = await db_session.execute(select(User).where(User.email == "loginhost@example.com"))
    user = result.scalar_one()
    user.is_active = False
    await db_session.commit()

    blocked_login = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "loginhost@example.com",
            "password": "StrongPassword!123",
        },
    )
    assert blocked_login.status_code == 403

    blocked_refresh = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rem_refresh},
    )
    assert blocked_refresh.status_code == 403


@pytest.mark.asyncio
async def test_long_password_over_72_bytes_and_soft_deleted_user(
    async_client: AsyncClient,
    db_session: AsyncSession,
):
    """Verify passwords >72 UTF-8 bytes work without 500 error and soft-deleted users are rejected."""
    from datetime import datetime, timezone

    long_password = ("ViệtNamPhotobooth" * 5) + "!123"  # >85 chars / >100 UTF-8 bytes
    reg_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "longpw@example.com",
            "password": long_password,
            "full_name": "Long Password Host",
            "terms_accepted": True,
        },
    )
    assert reg_resp.status_code == 201
    tokens = reg_resp.json()["data"]

    login_resp = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "longpw@example.com", "password": long_password},
    )
    assert login_resp.status_code == 200

    # Soft-delete user (deleted_at set while is_active remains True)
    result = await db_session.execute(select(User).where(User.email == "longpw@example.com"))
    user = result.scalar_one()
    user.deleted_at = datetime.now(timezone.utc)
    await db_session.commit()

    deleted_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "longpw@example.com", "password": long_password},
    )
    assert deleted_login.status_code == 401

    deleted_me = await async_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert deleted_me.status_code == 401
