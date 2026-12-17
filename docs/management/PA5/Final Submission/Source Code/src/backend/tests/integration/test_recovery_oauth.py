from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.services import auth_service, email_service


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
    first_forgot_resp = await async_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "recover@example.com"},
    )
    first_token = first_forgot_resp.json()["data"]["dev_reset_token"]

    # Request a second reset token -> should invalidate the first unused token
    forgot_resp = await async_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "recover@example.com"},
    )
    assert forgot_resp.status_code == 200
    raw_token = forgot_resp.json()["data"]["dev_reset_token"]
    assert raw_token
    assert raw_token != first_token

    superseded_resp = await async_client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": first_token,
            "new_password": "ResetPassword#2026",
            "confirm_password": "ResetPassword#2026",
        },
    )
    assert superseded_resp.status_code == 400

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

    # Attempt login with same email but mismatched Google subject ID -> must fail with 401
    async def mock_mismatched_sub(id_token: str):
        return {
            "sub": "different-google-sub-99999",
            "email": "googlehost@example.com",
            "email_verified": "true",
            "name": "Impersonator",
        }

    monkeypatch.setattr(auth_service, "verify_google_id_token", mock_mismatched_sub)
    bad_sub_resp = await async_client.post(
        "/api/v1/auth/google",
        json={"id_token": "mock-mismatched-sub-token", "remember_me": False},
    )
    assert bad_sub_resp.status_code == 401


@pytest.mark.asyncio
async def test_password_reset_email_dispatches_via_brevo_http_api(
    monkeypatch: pytest.MonkeyPatch,
):
    """Verify Brevo HTTP API is used for password reset emails when configured."""
    mock_send_brevo = AsyncMock()
    monkeypatch.setattr(email_service, "_brevo_is_configured", lambda: True)
    monkeypatch.setattr(email_service, "_smtp_is_configured", lambda: False)
    monkeypatch.setattr(email_service, "_send_via_brevo", mock_send_brevo)

    sent = await email_service.send_password_reset_email(
        to_email="host@example.com",
        full_name="Host User",
        raw_token="raw-token-123",
    )
    assert sent is True
    mock_send_brevo.assert_awaited_once()
    to_email, to_name, subject, plain_body, html_body = mock_send_brevo.call_args.args
    assert to_email == "host@example.com"
    assert to_name == "Host User"
    assert "SnapBooth" in subject
    assert "/reset-password?token=raw-token-123" in plain_body
    assert "/reset-password?token=raw-token-123" in html_body


@pytest.mark.asyncio
async def test_password_reset_email_brevo_failure_returns_false_safely(
    monkeypatch: pytest.MonkeyPatch,
):
    """Verify Brevo API errors return False without raising to keep forgot-password enumeration-safe."""
    monkeypatch.setattr(email_service, "_brevo_is_configured", lambda: True)
    monkeypatch.setattr(email_service, "_smtp_is_configured", lambda: False)
    monkeypatch.setattr(
        email_service,
        "_send_via_brevo",
        AsyncMock(side_effect=RuntimeError("Brevo API error 401: Unauthorized")),
    )

    sent = await email_service.send_password_reset_email(
        to_email="host@example.com",
        full_name="Host User",
        raw_token="raw-token-456",
    )
    assert sent is False
