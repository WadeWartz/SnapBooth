"""
Photo endpoints for camera captures and event album retrieval.
"""

from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import success_response
from app.db.session import get_db
from app.schemas.photo import PhotoCreateRequest, PhotoRead
from app.services import photo_service

router = APIRouter(prefix="/photos", tags=["Photos"])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Capture and Persist Photo")
async def create_photo(
    payload: PhotoCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Save a freshly captured photo strip/frame into the PostgreSQL database.
    """
    result = await photo_service.create_photo(db, payload)
    return success_response(
        data=result,
        message="Photo captured and saved to event album successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.get("/event/{event_id_or_code}", status_code=status.HTTP_200_OK, summary="List Event Photos")
async def list_event_photos(
    event_id_or_code: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve all photos associated with a specific event.
    """
    photos = await photo_service.get_event_photos(db, event_id_or_code)
    return success_response(
        data=photos,
        message="Event photos retrieved successfully",
        status_code=status.HTTP_200_OK,
    )
