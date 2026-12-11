"""Admin Photo review, moderation, and Report resolution operations."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.moderation import AuditLog, Report
from app.models.photo import Photo
from app.models.user import User
from app.schemas.admin import (
    AdminPhotoItem,
    AdminPhotoModerationResponse,
    AdminReportItem,
    AdminReportPhotoContext,
    AdminReportResolutionResponse,
    AdminPage,
)
from app.services import photo_service
from app.services.photo_outbox_service import enqueue_photo_status_notification

PHOTO_STATUSES = {"pending", "approved", "rejected", "hidden"}
HIDDEN_PRIOR_STATUSES = {"pending", "approved", "rejected"}


def _photo_item(photo: Photo, event_title: str) -> AdminPhotoItem:
    return AdminPhotoItem(
        id=photo.id,
        event_id=photo.event_id,
        event_title=event_title,
        uploader_name=photo.uploader_name,
        status=photo.status,
        status_before_hidden=photo.status_before_hidden,
        created_at=photo.created_at,
        image_url=photo.image_url,
        thumbnail_url=photo.thumbnail_url,
    )


async def list_photos(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    status_filter: str = "pending",
) -> AdminPage[AdminPhotoItem]:
    if status_filter not in PHOTO_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid Photo status filter.",
        )
    query = (
        select(Photo, Event.title)
        .join(Event, Event.id == Photo.event_id)
        .where(
            Photo.deleted_at.is_(None),
            Photo.status == status_filter,
        )
    )
    if status_filter == "hidden":
        # Host-hidden photos stay private to the Host's event unless reported by a user or hidden by an Admin.
        has_report = exists(select(1).where(Report.photo_id == Photo.id))
        hidden_by_admin = exists(
            select(1).where(
                AuditLog.target_type == "photo",
                AuditLog.target_id == Photo.id,
                AuditLog.action == "photo.hide",
            )
        )
        query = query.where(or_(has_report, hidden_by_admin))
    total = int(
        await db.scalar(
            select(func.count()).select_from(query.order_by(None).subquery())
        )
        or 0
    )
    rows = (
        await db.execute(
            query.order_by(Photo.created_at.desc(), Photo.id.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ).all()
    return AdminPage[AdminPhotoItem](
        items=[_photo_item(photo, event_title) for photo, event_title in rows],
        total=total,
        page=page,
        size=size,
    )


async def get_photo(
    db: AsyncSession,
    *,
    photo_id: uuid.UUID,
) -> AdminPhotoItem:
    row = (
        await db.execute(
            select(Photo, Event.title)
            .join(Event, Event.id == Photo.event_id)
            .where(
                Photo.id == photo_id,
                Photo.deleted_at.is_(None),
            )
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )
    photo, event_title = row
    return _photo_item(photo, event_title)


async def moderate_photo(
    db: AsyncSession,
    *,
    photo_id: uuid.UUID,
    admin: User,
    action: str,
    ip_address: Optional[str],
) -> AdminPhotoModerationResponse:
    photo = await db.scalar(
        select(Photo)
        .where(
            Photo.id == photo_id,
            Photo.deleted_at.is_(None),
        )
        .with_for_update()
    )
    if photo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found.",
        )

    previous_status = photo.status
    saved_status = photo.status_before_hidden
    if action == "approve" and previous_status in {"pending", "hidden"}:
        photo.status = "approved"
        photo.status_before_hidden = None
        audit_action = "photo_approved"
    elif action == "reject" and previous_status == "pending":
        photo.status = "rejected"
        photo.status_before_hidden = None
        audit_action = "photo_rejected"
    elif action == "hide" and previous_status in HIDDEN_PRIOR_STATUSES:
        photo.status_before_hidden = previous_status
        photo.status = "hidden"
        audit_action = "photo_hidden"
    elif (
        action == "restore"
        and previous_status == "hidden"
        and saved_status in HIDDEN_PRIOR_STATUSES
    ):
        photo.status = saved_status
        photo.status_before_hidden = None
        audit_action = "photo_restored"
    else:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Photo moderation transition is not allowed.",
        )

    now = datetime.now(timezone.utc)
    photo.updated_at = now
    enqueue_photo_status_notification(
        db,
        photo=photo,
        previous_status=previous_status,
        new_status=photo.status,
    )
    db.add(
        AuditLog(
            user_id=admin.id,
            action=audit_action,
            target_type="photo",
            target_id=str(photo.id),
            details={
                "status_before": previous_status,
                "status_after": photo.status,
                "status_before_hidden": saved_status,
            },
            ip_address=ip_address,
        )
    )
    await db.flush()
    return AdminPhotoModerationResponse(
        id=photo.id,
        status=photo.status,
        updated_at=photo.updated_at,
    )


async def list_reports(
    db: AsyncSession,
    *,
    page: int,
    size: int,
    status_filter: str = "pending",
) -> AdminPage[AdminReportItem]:
    if status_filter not in {"pending", "reviewed", "dismissed"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid Report status filter.",
        )
    query = (
        select(Report, Event, Photo)
        .join(Photo, Photo.id == Report.photo_id)
        .join(Event, Event.id == Photo.event_id)
        .where(Report.status == status_filter)
    )
    total = int(
        await db.scalar(
            select(func.count()).select_from(query.order_by(None).subquery())
        )
        or 0
    )
    rows = (
        await db.execute(
            query.order_by(Report.created_at.desc(), Report.id.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
    ).all()
    items = []
    for report, event, photo in rows:
        photo_context = None
        if photo.deleted_at is None:
            photo_context = AdminReportPhotoContext(
                id=photo.id,
                uploader_name=photo.uploader_name,
                status=photo.status,
                image_url=photo.image_url,
                thumbnail_url=photo.thumbnail_url,
            )
        items.append(
            AdminReportItem(
                id=report.id,
                reporter_name=report.reporter_name,
                reason=report.reason,
                status=report.status,
                created_at=report.created_at,
                resolved_at=report.resolved_at,
                event_id=event.id,
                event_title=event.title,
                photo=photo_context,
            )
        )
    return AdminPage[AdminReportItem](
        items=items,
        total=total,
        page=page,
        size=size,
    )


async def resolve_report(
    db: AsyncSession,
    *,
    report_id: uuid.UUID,
    admin: User,
    decision: str,
    ip_address: Optional[str],
) -> AdminReportResolutionResponse:
    report = await db.scalar(
        select(Report)
        .where(Report.id == report_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found.",
        )
    if report.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report has already been resolved.",
        )
    if decision not in {"accept", "dismiss"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid Report decision.",
        )

    resulting_status = "reviewed" if decision == "accept" else "dismissed"
    now = datetime.now(timezone.utc)
    report.status = resulting_status
    report.resolved_at = now
    db.add(
        AuditLog(
            user_id=admin.id,
            action="report_accepted" if decision == "accept" else "report_dismissed",
            target_type="report",
            target_id=str(report.id),
            details={
                "decision": decision,
                "photo_id": str(report.photo_id),
                "status_after": resulting_status,
            },
            ip_address=ip_address,
        )
    )
    await db.flush()

    photo_deleted = False
    cleanup_state = None
    if decision == "accept":
        _, photo_deleted, cleanup_state = await photo_service.delete_photo(
            db,
            report.photo_id,
            admin,
        )

    return AdminReportResolutionResponse(
        id=report.id,
        status=resulting_status,
        resolved_at=now,
        photo_deleted=photo_deleted,
        cleanup_state=cleanup_state,
    )
