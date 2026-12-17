from datetime import datetime, timedelta, timezone
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError

from app.core.security import create_jwt_token
from app.main import fastapi_app
from app.models.moderation import Report
from app.models.photo import Photo
from app.services import admin_account_service

@pytest.mark.asyncio
async def test_host_list_contract_and_authorization(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()

    missing = await async_client.get("/api/v1/admin/hosts")
    assert missing.status_code == 401

    host_denied = await async_client.get(
        "/api/v1/admin/hosts",
        headers={"Authorization": f"Bearer {principals['host_token']}"},
    )
    assert host_denied.status_code == 403

    admin_response = await async_client.get(
        "/api/v1/admin/hosts?page=1&size=1&status=all",
        headers={"Authorization": f"Bearer {principals['admin_token']}"},
    )
    assert admin_response.status_code == 200
    data = admin_response.json()["data"]
    assert set(data) == {"items", "total", "page", "size"}
    assert data["page"] == 1
    assert data["size"] == 1
    assert len(data["items"]) == 1
    assert {
        "hashed_password",
        "oauth_sub",
        "oauth_provider",
        "reset_tokens",
    }.isdisjoint(data["items"][0])

    invalid_paging = await async_client.get(
        "/api/v1/admin/hosts?page=0&size=101",
        headers={"Authorization": f"Bearer {principals['admin_token']}"},
    )
    assert invalid_paging.status_code == 422


@pytest.mark.asyncio
async def test_host_suspension_contract_validates_reason_and_target(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    host_id = principals["host"].id
    admin_id = principals["admin"].id
    headers = {"Authorization": f"Bearer {principals['admin_token']}"}

    empty_reason = await async_client.post(
        f"/api/v1/admin/hosts/{host_id}/suspend",
        headers=headers,
        json={"reason": "   "},
    )
    assert empty_reason.status_code == 422

    non_host_target = await async_client.post(
        f"/api/v1/admin/hosts/{admin_id}/suspend",
        headers=headers,
        json={"reason": "Not a Host"},
    )
    assert non_host_target.status_code == 404
    assert "email" not in non_host_target.text


@pytest.mark.asyncio
async def test_host_list_database_failures_are_sanitized(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
    monkeypatch,
):
    principals = authorization_principals
    await db_session.commit()

    async def fail_list(*args, **kwargs):
        raise SQLAlchemyError("database connection secret")

    monkeypatch.setattr(admin_account_service, "list_hosts", fail_list)
    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as error_client:
        response = await error_client.get(
            "/api/v1/admin/hosts",
            headers={"Authorization": f"Bearer {principals['admin_token']}"},
        )

    assert response.status_code == 500
    assert response.json()["success"] is False
    assert "database connection secret" not in response.text


@pytest.mark.asyncio
async def test_every_host_admin_route_requires_a_current_active_admin(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    host_id = str(principals["host"].id)
    expired_token = create_jwt_token(
        subject=str(principals["admin"].id),
        role="admin",
        token_type="access",
        expires_delta=timedelta(seconds=-1),
    )
    route_requests = [
        ("GET", "/api/v1/admin/hosts", None),
        (
            "POST",
            f"/api/v1/admin/hosts/{host_id}/suspend",
            {"reason": "Policy violation"},
        ),
        ("POST", f"/api/v1/admin/hosts/{host_id}/reactivate", None),
    ]
    callers = [
        (None, 401),
        ("invalid", 401),
        ("not.a.valid.jwt", 401),
        (expired_token, 401),
        (principals["guest_token"], 403),
        (principals["host_token"], 403),
        (principals["inactive_admin_token"], 403),
        (principals["deleted_admin_token"], 401),
    ]

    for method, path, body in route_requests:
        for token, expected_status in callers:
            headers = (
                {"Authorization": f"Bearer {token}"}
                if token is not None
                else {}
            )
            response = await async_client.request(
                method,
                path,
                headers=headers,
                json=body,
            )
            assert response.status_code == expected_status
            assert response.json()["success"] is False

    unknown_target = await async_client.post(
        f"/api/v1/admin/hosts/{uuid.uuid4()}/reactivate",
        headers={
            "Authorization": f"Bearer {principals['admin_token']}",
        },
    )
    assert unknown_target.status_code == 404


@pytest.mark.asyncio
async def test_photo_moderation_contract_is_admin_only_and_excludes_provider_ids(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id="private/provider/photo",
        uploader_name="Review Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumb.jpg",
        layout_type="single",
        status="pending",
    )
    other_event_photo = Photo(
        event_id=principals["other_event"].id,
        guest_session_id=principals["other_guest"].id,
        public_id="private/provider/other-event-photo",
        uploader_name="Other Event Guest",
        image_url="https://media.example.test/other-event.jpg",
        thumbnail_url="https://media.example.test/other-event-thumb.jpg",
        layout_type="single",
        status="pending",
    )
    db_session.add_all([photo, other_event_photo])
    await db_session.commit()
    photo_id = str(photo.id)
    admin_headers = {
        "Authorization": f"Bearer {principals['admin_token']}",
    }

    pending = await async_client.get(
        "/api/v1/admin/photos?status=pending&page=1&size=10",
        headers=admin_headers,
    )
    detail = await async_client.get(
        f"/api/v1/admin/photos/{photo_id}",
        headers=admin_headers,
    )
    assert pending.status_code == 200
    assert detail.status_code == 200
    pending_items = pending.json()["data"]["items"]
    assert {item["id"] for item in pending_items} == {
        photo_id,
        str(other_event_photo.id),
    }
    assert detail.json()["data"]["id"] == photo_id
    assert "public_id" not in detail.json()["data"]

    invalid_action = await async_client.patch(
        f"/api/v1/admin/photos/{photo_id}/moderation",
        headers=admin_headers,
        json={"action": "pending"},
    )
    assert invalid_action.status_code == 422

    rejected = await async_client.patch(
        f"/api/v1/admin/photos/{photo_id}/moderation",
        headers={"Authorization": f"Bearer {principals['host_token']}"},
        json={"action": "approve"},
    )
    assert rejected.status_code == 403

    approved = await async_client.patch(
        f"/api/v1/admin/photos/{photo_id}/moderation",
        headers=admin_headers,
        json={"action": "approve"},
    )
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "approved"
    assert "public_id" not in approved.json()["data"]

    repeated = await async_client.patch(
        f"/api/v1/admin/photos/{photo_id}/moderation",
        headers=admin_headers,
        json={"action": "approve"},
    )
    assert repeated.status_code == 409
    await db_session.execute(
        update(Photo)
        .where(Photo.id == uuid.UUID(photo_id))
        .values(deleted_at=datetime.now(timezone.utc))
    )
    await db_session.commit()
    deleted_detail = await async_client.get(
        f"/api/v1/admin/photos/{photo_id}",
        headers=admin_headers,
    )
    assert deleted_detail.status_code == 404


@pytest.mark.asyncio
async def test_every_photo_admin_route_rejects_non_admin_credentials(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id="private/provider/photo",
        uploader_name="Review Guest",
        image_url="https://media.example.test/photo.jpg",
        thumbnail_url="https://media.example.test/thumb.jpg",
        layout_type="single",
        status="pending",
    )
    db_session.add(photo)
    await db_session.flush()
    photo_id = str(photo.id)
    expired_token = create_jwt_token(
        subject=str(principals["admin"].id),
        role="admin",
        token_type="access",
        expires_delta=timedelta(seconds=-1),
    )
    routes = [
        ("GET", "/api/v1/admin/photos?status=pending", None),
        ("GET", f"/api/v1/admin/photos/{photo_id}", None),
        (
            "PATCH",
            f"/api/v1/admin/photos/{photo_id}/moderation",
            {"action": "approve"},
        ),
    ]
    callers = [
        (None, 401),
        ("invalid", 401),
        ("not.a.valid.jwt", 401),
        (expired_token, 401),
        (principals["guest_token"], 403),
        (principals["host_token"], 403),
        (principals["inactive_admin_token"], 403),
        (principals["deleted_admin_token"], 401),
    ]
    await db_session.commit()

    for method, path, body in routes:
        for token, expected_status in callers:
            headers = (
                {"Authorization": f"Bearer {token}"}
                if token is not None
                else {}
            )
            response = await async_client.request(
                method,
                path,
                headers=headers,
                json=body,
            )
            assert response.status_code == expected_status


@pytest.mark.asyncio
async def test_report_queue_and_resolution_contract_with_deleted_photo(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id="private/provider/reported-photo",
        uploader_name="Reported Guest",
        image_url="https://media.example.test/deleted.jpg",
        thumbnail_url="https://media.example.test/deleted-thumb.jpg",
        layout_type="single",
        status="approved",
        deleted_at=datetime.now(timezone.utc),
    )
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Reported content",
        status="pending",
    )
    db_session.add(report)
    await db_session.commit()
    report_id = str(report.id)
    admin_headers = {
        "Authorization": f"Bearer {principals['admin_token']}",
    }

    queue = await async_client.get(
        "/api/v1/admin/reports?status=pending&page=1&size=10",
        headers=admin_headers,
    )
    assert queue.status_code == 200
    item = queue.json()["data"]["items"][0]
    assert item["id"] == report_id
    assert item["reporter_name"] == "Album Guest"
    assert item["photo"] is None
    assert "private/provider/reported-photo" not in queue.text
    assert "deleted.jpg" not in queue.text

    invalid_decision = await async_client.post(
        f"/api/v1/admin/reports/{report_id}/resolve",
        headers=admin_headers,
        json={"decision": "review"},
    )
    assert invalid_decision.status_code == 422

    resolved = await async_client.post(
        f"/api/v1/admin/reports/{report_id}/resolve",
        headers=admin_headers,
        json={"decision": "accept"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["data"]["status"] == "reviewed"
    assert resolved.json()["data"]["photo_deleted"] is False


@pytest.mark.asyncio
async def test_every_report_admin_route_rejects_non_admin_credentials(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id="private/provider/reported-photo",
        uploader_name="Reported Guest",
        image_url="https://media.example.test/reported.jpg",
        thumbnail_url="https://media.example.test/reported-thumb.jpg",
        layout_type="single",
        status="pending",
    )
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Reported content",
        status="pending",
    )
    db_session.add(report)
    await db_session.flush()
    report_id = str(report.id)
    expired_token = create_jwt_token(
        subject=str(principals["admin"].id),
        role="admin",
        token_type="access",
        expires_delta=timedelta(seconds=-1),
    )
    routes = [
        ("GET", "/api/v1/admin/overview", None),
        ("GET", "/api/v1/admin/events/live?page=1&size=10", None),
        ("GET", "/api/v1/admin/reports?status=pending", None),
        (
            "POST",
            f"/api/v1/admin/reports/{report_id}/resolve",
            {"decision": "accept"},
        ),
    ]
    callers = [
        (None, 401),
        ("invalid", 401),
        ("not.a.valid.jwt", 401),
        (expired_token, 401),
        (principals["guest_token"], 403),
        (principals["host_token"], 403),
        (principals["inactive_admin_token"], 403),
        (principals["deleted_admin_token"], 401),
    ]
    await db_session.commit()

    for method, path, body in routes:
        for token, expected_status in callers:
            headers = (
                {"Authorization": f"Bearer {token}"}
                if token is not None
                else {}
            )
            response = await async_client.request(
                method,
                path,
                headers=headers,
                json=body,
            )
            assert response.status_code == expected_status


@pytest.mark.asyncio
async def test_dashboard_contract_uses_current_counts_and_safe_pagination(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    headers = {"Authorization": f"Bearer {principals['admin_token']}"}

    overview = await async_client.get(
        "/api/v1/admin/overview",
        headers=headers,
    )
    live_events = await async_client.get(
        "/api/v1/admin/events/live?page=1&size=1",
        headers=headers,
    )
    assert overview.status_code == 200
    assert set(overview.json()["data"]) == {
        "total_hosts",
        "live_events",
        "total_photos",
        "pending_reports",
    }
    assert live_events.status_code == 200
    assert set(live_events.json()["data"]) == {"items", "total", "page", "size"}
    assert live_events.json()["data"]["size"] == 1
    if live_events.json()["data"]["items"]:
        item = live_events.json()["data"]["items"][0]
        assert {
            "id",
            "title",
            "status",
            "start_time",
            "end_time",
            "host_id",
            "host_full_name",
        } == set(item)
        assert "hashed_password" not in item

    invalid_paging = await async_client.get(
        "/api/v1/admin/events/live?page=0&size=101",
        headers=headers,
    )
    assert invalid_paging.status_code == 422
