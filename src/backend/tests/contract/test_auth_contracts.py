import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_standard_response_envelope_on_register_and_errors(async_client: AsyncClient):
    """Verify Constitution Section 4.1 Rule 5 uniform JSON envelope on both success and errors."""
    # 1. Validation error (422) envelope check
    invalid_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "short",
            "full_name": "Test Host",
            "terms_accepted": True,
        },
    )
    assert invalid_resp.status_code == 422
    body = invalid_resp.json()
    assert set(body.keys()) == {"success", "data", "message"}
    assert body["success"] is False
    assert body["data"] is None
    assert isinstance(body["message"], str)

    # 2. Successful registration (201) envelope check
    valid_resp = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "contract@example.com",
            "password": "ValidPassword!123",
            "full_name": "Contract Host",
            "terms_accepted": True,
        },
    )
    assert valid_resp.status_code == 201
    success_body = valid_resp.json()
    assert set(success_body.keys()) == {"success", "data", "message"}
    assert success_body["success"] is True
    assert "access_token" in success_body["data"]
    assert "refresh_token" in success_body["data"]
    assert "user" in success_body["data"]
    assert "hashed_password" not in success_body["data"]["user"]

    # 3. Unauthorized error (401) envelope check
    unauth_resp = await async_client.post(
        "/api/v1/auth/login",
        json={
            "email": "contract@example.com",
            "password": "WrongPassword!999",
        },
    )
    assert unauth_resp.status_code == 401
    unauth_body = unauth_resp.json()
    assert unauth_body["success"] is False
    assert unauth_body["data"] is None
    assert "Invalid email or password" in unauth_body["message"]
