"""SQL-backed Admin overview and Live Event monitor queries."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.moderation import Report
from app.models.photo import Photo
from app.models.user import User
from app.schemas.admin import (
    AdminLiveEventItem,
    AdminOverview,
    AdminPage,
    AdminReportItem,
)
from app.services import admin_moderation_service


async def get_overview(db: AsyncSession) -> AdminOverview:
    total_hosts = (
        select(func.count(User.id))
        .where(
            User.role == "host",
            User.deleted_at.is_(None),
        )
        .scalar_subquery()
    )
    live_events = (
        select(func.count(Event.id))
        .where(
            Event.status == "active",
            Event.deleted_at.is_(None),
        )
        .scalar_subquery()
    )
    total_photos = (
        select(func.count(Photo.id))
        .where(Photo.deleted_at.is_(None))
        .scalar_subquery()
    )
    pending_reports = (
        select(func.count(Report.id))
        .where(Report.status == "pending")
        .scalar_subquery()
    )
    row = (
        await db.execute(
            select(
                total_hosts.label("total_hosts"),
                live_events.label("live_events"),
                total_photos.label("total_photos"),
                pending_reports.label("pending_reports"),
            )
        )
    ).one()
    return AdminOverview(
        total_hosts=int(row.total_hosts or 0),
        live_events=int(row.live_events or 0),
        total_photos=int(row.total_photos or 0),
        pending_reports=int(row.pending_reports or 0),
    )


async def list_live_events(
    db: AsyncSession,
    *,
    page: int,
    size: int,
) -> AdminPage[AdminLiveEventItem]:
    query = (
        select(Event, User.id, User.full_name)
        .join(User, User.id == Event.host_id)
        .where(
            Event.status == "active",
            Event.deleted_at.is_(None),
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
            query.order_by(Event.created_at.desc(), Event.id.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ).all()
    items = [
        AdminLiveEventItem(
            id=event.id,
            title=event.title,
            status="active",
            start_time=event.start_time,
            end_time=event.end_time,
            host_id=host_id,
            host_full_name=host_full_name,
        )
        for event, host_id, host_full_name in rows
    ]
    return AdminPage[AdminLiveEventItem](
        items=items,
        total=total,
        page=page,
        size=size,
    )


async def list_report_queue(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    status_filter: str = "pending",
) -> AdminPage[AdminReportItem]:
    return await admin_moderation_service.list_reports(
        db,
        page=page,
        size=size,
        status_filter=status_filter,
    )
