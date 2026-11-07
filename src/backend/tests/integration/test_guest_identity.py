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
