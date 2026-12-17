"""Admin Host account listing and lifecycle operations."""

import uuid
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.moderation import AuditLog
from app.models.user import User
from app.schemas.admin import AdminHostListItem, AdminHostStatusResponse, AdminPage


async def list_hosts(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    status_filter: str = "all",
    search: Optional[str] = None,
) -> AdminPage[AdminHostListItem]:
    if status_filter not in {"all", "active", "banned"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid Host status filter.",
        )

    event_count = (
        select(func.count(Event.id))
        .where(Event.host_id == User.id, Event.deleted_at.is_(None))
        .correlate(User)
        .scalar_subquery()
    )
    query = select(User, event_count.label("event_count")).where(
        User.role == "host",
        User.deleted_at.is_(None),
    )
    if status_filter == "active":
        query = query.where(User.is_active.is_(True))
    elif status_filter == "banned":
        query = query.where(User.is_active.is_(False))

    normalized_search = search.strip() if search else ""
    if normalized_search:
        search_term = normalized_search.lower()
        query = query.where(
            or_(
                func.lower(User.full_name).contains(search_term, autoescape=True),
                func.lower(User.email).contains(search_term, autoescape=True),
            )
        )

    total = int(
        await db.scalar(
            select(func.count()).select_from(query.order_by(None).subquery())
        )
        or 0
    )
    rows = (
        await db.execute(
            query.order_by(User.created_at.desc(), User.id.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ).all()
    items = [
        AdminHostListItem(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            created_at=user.created_at,
            event_count=int(count),
            status="active" if user.is_active else "banned",
        )
        for user, count in rows
    ]
    return AdminPage[AdminHostListItem](
        items=items,
        total=total,
        page=page,
        size=size,
    )


async def _locked_host(db: AsyncSession, host_id: uuid.UUID) -> User:
    host = await db.scalar(
        select(User)
        .where(
            User.id == host_id,
            User.role == "host",
            User.deleted_at.is_(None),
        )
        .with_for_update()
    )
    if host is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Host account not found.",
        )
    return host


def _host_status_response(host: User) -> AdminHostStatusResponse:
    return AdminHostStatusResponse(
        id=host.id,
        status="active" if host.is_active else "banned",
        is_active=host.is_active,
    )


async def suspend_host(
    db: AsyncSession,
    *,
    host_id: uuid.UUID,
    admin: User,
    reason: str,
    ip_address: Optional[str],
) -> AdminHostStatusResponse:
    host = await _locked_host(db, host_id)
    if host.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Host account not found.",
        )
    if not host.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Host account is already suspended.",
        )

    host.is_active = False
    host.session_revision += 1
    db.add(
        AuditLog(
            user_id=admin.id,
            action="host_suspended",
            target_type="user",
            target_id=str(host.id),
            details={
                "reason": reason,
                "is_active_before": True,
                "is_active_after": False,
                "session_revision": host.session_revision,
            },
            ip_address=ip_address,
        )
    )
    await db.flush()
    return _host_status_response(host)


async def reactivate_host(
    db: AsyncSession,
    *,
    host_id: uuid.UUID,
    admin: User,
    ip_address: Optional[str],
) -> AdminHostStatusResponse:
    host = await _locked_host(db, host_id)
    if not host.is_active:
        host.is_active = True
        db.add(
            AuditLog(
                user_id=admin.id,
                action="host_reactivated",
                target_type="user",
                target_id=str(host.id),
                details={
                    "is_active_before": False,
                    "is_active_after": True,
                    "session_revision": host.session_revision,
                },
                ip_address=ip_address,
            )
        )
        await db.flush()
        return _host_status_response(host)

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Host account is already active.",
    )
