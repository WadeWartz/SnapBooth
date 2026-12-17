"""Validated shared schemas for the Admin API."""

import uuid
from datetime import datetime
from typing import Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, Field, field_validator

T = TypeVar("T")
AdminHostStatus = Literal["active", "banned"]
AdminPhotoStatus = Literal["pending", "approved", "rejected", "hidden"]
AdminPhotoAction = Literal["approve", "reject", "hide", "restore"]
AdminReportStatus = Literal["pending", "reviewed", "dismissed"]
AdminReportDecision = Literal["accept", "dismiss"]


class AdminPageParams(BaseModel):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)


class AdminPage(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    size: int = Field(ge=1, le=100)


class AdminHostListItem(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    created_at: datetime
    event_count: int = Field(ge=0)
    status: AdminHostStatus


class AdminHostSuspendRequest(BaseModel):
    reason: str = Field(min_length=1)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("reason must not be blank")
        return trimmed


class AdminHostStatusResponse(BaseModel):
    id: uuid.UUID
    status: AdminHostStatus
    is_active: bool


class AdminPhotoItem(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    event_title: str
    uploader_name: str
    status: AdminPhotoStatus
    status_before_hidden: Optional[AdminPhotoStatus] = None
    created_at: datetime
    image_url: str
    thumbnail_url: str


class AdminPhotoModerationRequest(BaseModel):
    action: AdminPhotoAction


class AdminPhotoModerationResponse(BaseModel):
    id: uuid.UUID
    status: AdminPhotoStatus
    updated_at: datetime


class AdminReportPhotoContext(BaseModel):
    id: uuid.UUID
    uploader_name: str
    status: AdminPhotoStatus
    image_url: str
    thumbnail_url: str


class AdminReportItem(BaseModel):
    id: uuid.UUID
    reporter_name: str
    reason: str
    status: AdminReportStatus
    created_at: datetime
    resolved_at: Optional[datetime] = None
    event_id: uuid.UUID
    event_title: str
    photo: Optional[AdminReportPhotoContext] = None


class AdminReportResolutionRequest(BaseModel):
    decision: AdminReportDecision


class AdminReportResolutionResponse(BaseModel):
    id: uuid.UUID
    status: AdminReportStatus
    resolved_at: datetime
    photo_deleted: bool
    cleanup_state: Optional[str] = None


class AdminOverview(BaseModel):
    total_hosts: int = Field(ge=0)
    live_events: int = Field(ge=0)
    total_photos: int = Field(ge=0)
    pending_reports: int = Field(ge=0)


class AdminLiveEventItem(BaseModel):
    id: uuid.UUID
    title: str
    status: Literal["active"]
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    host_id: uuid.UUID
    host_full_name: str


class AdminEventItem(BaseModel):
    id: uuid.UUID
    title: str
    event_code: str
    status: Literal["draft", "active", "locked", "archived"]
    host_id: uuid.UUID
    host_full_name: str
    host_email: str
    photo_count: int = Field(ge=0)
    guest_count: int = Field(ge=0)
    created_at: datetime
