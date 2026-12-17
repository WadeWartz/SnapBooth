import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.main import fastapi_app
from app.models.moderation import Report
from app.models.photo import Photo
from app.services import admin_dashboard_service


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_admin_dashboard_overview_live_events_and_report_queue(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    photo = Photo(
        event_id=principals["event"].id,
        guest_session_id=principals["guest"].id,
        public_id=f"photos/{uuid.uuid4()}",
        uploader_name="Dashboard Guest",
        image_url="https://media.example.test/dashboard.jpg",
        thumbnail_url="https://media.example.test/dashboard-thumb.jpg",
        layout_type="single",
        status="pending",
    )
    report = Report(
        photo=photo,
        reporter_name="Album Guest",
        reason="Dashboard queue context",
        status="pending",
    )
    db_session.add(report)
    await db_session.commit()
    admin_headers = _auth(principals["admin_token"])

    overview = await async_client.get(
        "/api/v1/admin/overview",
        headers=admin_headers,
    )
    live_events = await async_client.get(
        "/api/v1/admin/events/live?page=1&size=1",
        headers=admin_headers,
    )
    report_queue = await async_client.get(
        "/api/v1/admin/reports?status=pending&page=1&size=10",
        headers=admin_headers,
    )

    assert overview.status_code == 200
    assert overview.json()["data"] == {
        "total_hosts": 2,
        "live_events": 2,
        "total_photos": 1,
        "pending_reports": 1,
    }
    assert live_events.status_code == 200
    assert live_events.json()["data"]["total"] == 2
    assert len(live_events.json()["data"]["items"]) == 1
    event_item = live_events.json()["data"]["items"][0]
    assert "host_full_name" in event_item
    assert "hashed_password" not in event_item
    assert report_queue.status_code == 200
    assert report_queue.json()["data"]["items"][0]["reason"] == (
        "Dashboard queue context"
    )

    for path in (
        "/api/v1/admin/overview",
        "/api/v1/admin/events/live",
        "/api/v1/admin/reports",
    ):
        denied = await async_client.get(
            path,
            headers=_auth(principals["host_token"]),
        )
        assert denied.status_code == 403
        assert denied.json()["success"] is False


@pytest.mark.asyncio
async def test_dashboard_database_failure_is_sanitized(
    async_client: AsyncClient,
    db_session,
    authorization_principals,
    monkeypatch,
):
    principals = authorization_principals
    await db_session.commit()

    async def fail_overview(session):
        raise SQLAlchemyError("database connection secret")

    monkeypatch.setattr(admin_dashboard_service, "get_overview", fail_overview)
    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as error_client:
        response = await error_client.get(
            "/api/v1/admin/overview",
            headers=_auth(principals["admin_token"]),
        )

    assert response.status_code == 500
    assert response.json()["success"] is False
    assert "database connection secret" not in response.text
