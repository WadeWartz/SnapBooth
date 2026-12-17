"""Pydantic response shapes for transient photo-download operations."""

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


OperationState = Literal["queued", "preparing", "ready", "failed"]


class DownloadStateTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sequence: int
    state: OperationState
    occurred_at: datetime


class DownloadFailure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str


class DownloadOperationData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: UUID
    event_id: UUID
    state: OperationState
    processed_photos: int
    total_photos: int
    state_transitions: list[DownloadStateTransition]
    partial: bool
    skipped_photos: int
    download_url: Optional[str] = None
    failure: Optional[DownloadFailure] = None
