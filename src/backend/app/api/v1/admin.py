"""Admin-only Backend API router."""

import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_admin
from app.core.responses import success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.admin import (
    AdminHostSuspendRequest,
    AdminPhotoModerationRequest,
    AdminReportResolutionRequest,
)
from app.services import (
    admin_account_service,
    admin_dashboard_service,
    admin_moderation_service,
)

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/hosts", status_code=status.HTTP_200_OK)
async def list_hosts(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    status_filter: Literal["all", "active", "banned"] = Query(
        default="all",
        alias="status",
    ),
    search: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_account_service.list_hosts(
        db,
        page=page,
        size=size,
        status_filter=status_filter,
        search=search,
    )
    return success_response(
        data=result,
        message="Hosts retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.post("/hosts/{host_id}/suspend", status_code=status.HTTP_200_OK)
async def suspend_host(
    host_id: uuid.UUID,
    payload: AdminHostSuspendRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_account_service.suspend_host(
        db,
        host_id=host_id,
        admin=admin,
        reason=payload.reason,
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data=result,
        message="Host suspended successfully",
        status_code=status.HTTP_200_OK,
    )


@router.post("/hosts/{host_id}/reactivate", status_code=status.HTTP_200_OK)
async def reactivate_host(
    host_id: uuid.UUID,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_account_service.reactivate_host(
        db,
        host_id=host_id,
        admin=admin,
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data=result,
        message="Host reactivated successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/photos", status_code=status.HTTP_200_OK)
async def list_photos(
    status_filter: Literal["pending", "approved", "rejected", "hidden"] = Query(
        default="pending",
        alias="status",
    ),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_moderation_service.list_photos(
        db,
        page=page,
        size=size,
        status_filter=status_filter,
    )
    return success_response(
        data=result,
        message="Photos retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/photos/{photo_id}", status_code=status.HTTP_200_OK)
async def get_photo(
    photo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await admin_moderation_service.get_photo(
        db,
        photo_id=photo_id,
    )
    return success_response(
        data=result,
        message="Photo retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.patch(
    "/photos/{photo_id}/moderation",
    status_code=status.HTTP_200_OK,
)
async def moderate_photo(
    photo_id: uuid.UUID,
    payload: AdminPhotoModerationRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_moderation_service.moderate_photo(
        db,
        photo_id=photo_id,
        admin=admin,
        action=payload.action,
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data=result,
        message="Photo moderated successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/reports", status_code=status.HTTP_200_OK)
async def list_reports(
    status_filter: Literal["pending", "reviewed", "dismissed"] = Query(
        default="pending",
        alias="status",
    ),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_dashboard_service.list_report_queue(
        db,
        page=page,
        size=size,
        status_filter=status_filter,
    )
    return success_response(
        data=result,
        message="Reports retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.post(
    "/reports/{report_id}/resolve",
    status_code=status.HTTP_200_OK,
)
async def resolve_report(
    report_id: uuid.UUID,
    payload: AdminReportResolutionRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_moderation_service.resolve_report(
        db,
        report_id=report_id,
        admin=admin,
        decision=payload.decision,
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data=result,
        message="Report resolved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/overview", status_code=status.HTTP_200_OK)
async def get_overview(
    db: AsyncSession = Depends(get_db),
):
    result = await admin_dashboard_service.get_overview(db)
    return success_response(
        data=result,
        message="Admin overview retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/events/live", status_code=status.HTTP_200_OK)
async def list_live_events(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_dashboard_service.list_live_events(
        db,
        page=page,
        size=size,
    )
    return success_response(
        data=result,
        message="Live Events retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.get("/events", status_code=status.HTTP_200_OK)
async def list_all_events(
    status_filter: Literal["all", "draft", "active", "locked", "archived"] = Query(
        default="all",
        alias="status",
    ),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_dashboard_service.list_all_events(
        db,
        page=page,
        size=size,
        status_filter=status_filter,
        search=search,
    )
    return success_response(
        data=result,
        message="Events retrieved successfully",
        status_code=status.HTTP_200_OK,
    )


@router.delete("/events/{event_id}", status_code=status.HTTP_200_OK)
async def delete_event(
    event_id: uuid.UUID,
    request: Request,
    reason: Optional[str] = Query(default=None, max_length=500),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_dashboard_service.delete_event_as_admin(
        db,
        event_id=event_id,
        admin=admin,
        reason=reason,
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data=result,
        message="Event deleted successfully",
        status_code=status.HTTP_200_OK,
    )
