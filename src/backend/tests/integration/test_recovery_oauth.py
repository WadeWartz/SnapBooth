import pytest
from httpx import AsyncClient

from app.services import auth_service


@pytest.mark.asyncio
async def test_password_recovery_single_use_and_enumeration_safety(async_client: AsyncClient):
    """US4: Verify forgot-password enumeration safety and single-use reset token consumption."""
    await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "recover@example.com",
            "password": "OldPassword!123",
            "full_name": "Recovery Host",
            "terms_accepted": True,
        },
    )

    # 1. Request reset for non-existent email -> still returns 200 OK (enumeration-safe)
    non_exist_resp = await async_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@example.com"},
    )
    assert non_exist_resp.status_code == 200
    assert "dev_reset_token" not in non_exist_resp.json()["data"]

    # 2. Request reset for registered email -> returns 200 OK and dev_reset_token in dev/test env
    forgot_resp = await async_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "recover@example.com"},
    )
    assert forgot_resp.status_code == 200
    raw_token = forgot_resp.json()["data"]["dev_reset_token"]
    assert raw_token

    # 3. Consume reset token to set new password
    reset_resp = await async_client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "ResetPassword#2026",
            "confirm_password": "ResetPassword#2026",
        },
    )
    assert reset_resp.status_code == 200

    # 4. Replay the exact same reset token -> must fail with 400 Bad Request (SC-005)
    replay_resp = await async_client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "AnotherPassword#2026",
            "confirm_password": "AnotherPassword#2026",
        },
    )
    assert replay_resp.status_code == 400
    assert "already been used" in replay_resp.json()["message"]

    # 5. Verify login with new password works
    login_resp = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "recover@example.com", "password": "ResetPassword#2026"},
    )
    assert login_resp.status_code == 200


@pytest.mark.asyncio
async def test_google_oauth_onboarding_and_account_linking(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
):
    """US4: Verify 1-click Google OAuth sign-in creates or links Host account."""

    async def mock_verify_google_id_token(id_token: str):
        return {
            "sub": "google-oauth-sub-12345",
            "email": "googlehost@example.com",
            "email_verified": "true",
            "name": "Google OAuth Host",
        }

    monkeypatch.setattr(auth_service, "verify_google_id_token", mock_verify_google_id_token)

    oauth_resp = await async_client.post(
        "/api/v1/auth/google",
        json={"id_token": "mock-valid-google-token", "remember_me": True},
    )
    assert oauth_resp.status_code == 200
    data = oauth_resp.json()["data"]
    assert data["user"]["email"] == "googlehost@example.com"
    assert data["user"]["oauth_provider"] == "google"
    assert data["user"]["role"] == "host"
    assert "access_token" in data
