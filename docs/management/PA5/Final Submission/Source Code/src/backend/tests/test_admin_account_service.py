import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.moderation import AuditLog
from app.models.user import User
from app.services import admin_account_service


@pytest.mark.asyncio
async def test_list_hosts_filters_searches_and_paginates(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()

    result = await admin_account_service.list_hosts(
        db_session,
        page=1,
        size=1,
        status_filter="active",
        search=principals["host"].email.split("@")[0],
    )

    assert result.total == 1
    assert len(result.items) == 1
    assert result.items[0].id == principals["host"].id
    assert result.items[0].email == principals["host"].email
    assert result.items[0].event_count == 1
    assert result.items[0].status == "active"
    assert not hasattr(result.items[0], "hashed_password")

    inactive_result = await admin_account_service.list_hosts(
        db_session,
        page=1,
        size=10,
        status_filter="banned",
        search="inactive",
    )
    assert inactive_result.total == 0


@pytest.mark.asyncio
async def test_host_suspension_and_reactivation_stage_audit_records(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()
    host = principals["host"]
    admin = principals["admin"]

    suspended = await admin_account_service.suspend_host(
        db_session,
        host_id=host.id,
        admin=admin,
        reason="Policy violation",
        ip_address="192.0.2.10",
    )
    assert suspended.status == "banned"
    assert suspended.is_active is False
    assert host.session_revision == 1
    assert principals["event"].status == "active"

    suspension_audit = (
        await db_session.execute(
            select(AuditLog).where(
                AuditLog.target_type == "user",
                AuditLog.target_id == str(host.id),
            )
        )
    ).scalar_one()
    assert suspension_audit.user_id == admin.id
    assert suspension_audit.action == "host_suspended"
    assert suspension_audit.details["reason"] == "Policy violation"
    assert suspension_audit.ip_address == "192.0.2.10"

    reactivated = await admin_account_service.reactivate_host(
        db_session,
        host_id=host.id,
        admin=admin,
        ip_address="192.0.2.10",
    )
    assert reactivated.status == "active"
    assert reactivated.is_active is True
    assert host.session_revision == 1

    audit_count = await db_session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.target_id == str(host.id))
    )
    assert audit_count == 2


@pytest.mark.asyncio
async def test_host_lifecycle_rejects_self_and_repeated_actions(
    db_session,
    authorization_principals,
):
    principals = authorization_principals
    await db_session.commit()

    with pytest.raises(HTTPException) as self_suspension:
        await admin_account_service.suspend_host(
            db_session,
            host_id=principals["admin"].id,
            admin=principals["admin"],
            reason="Not allowed",
            ip_address=None,
        )
    assert self_suspension.value.status_code == 404

    host = principals["host"]
    await admin_account_service.suspend_host(
        db_session,
        host_id=host.id,
        admin=principals["admin"],
        reason="Policy violation",
        ip_address=None,
    )
    with pytest.raises(HTTPException) as repeated_suspension:
        await admin_account_service.suspend_host(
            db_session,
            host_id=host.id,
            admin=principals["admin"],
            reason="Policy violation",
            ip_address=None,
        )
    assert repeated_suspension.value.status_code == 409

    await admin_account_service.reactivate_host(
        db_session,
        host_id=host.id,
        admin=principals["admin"],
        ip_address=None,
    )
    with pytest.raises(HTTPException) as repeated_reactivation:
        await admin_account_service.reactivate_host(
            db_session,
            host_id=host.id,
            admin=principals["admin"],
            ip_address=None,
        )
    assert repeated_reactivation.value.status_code == 409
