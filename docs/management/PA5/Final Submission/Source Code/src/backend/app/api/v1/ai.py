"""
API endpoints for the Backend AI Concept Advisor (UC09).

Endpoints (mounted under /api/v1/ai):
  POST /api/v1/ai/recommend — Single-Shot AI concept recommendation with fallback
  GET  /api/v1/ai/refine    — Client-side tag switching refinement (zero AI calls)
  GET  /api/v1/ai/tags      — Canonical tag taxonomy & quick-topic chips
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import PhotoAlbumActor, get_optional_actor
from app.core.responses import success_response
from app.db.session import get_db
from app.schemas.ai import AssetType, ConceptRecommendRequest
from app.services import ai_service

router = APIRouter()


@router.post("/recommend", summary="Recommend graphic assets from natural-language prompt")
async def recommend_concept_assets(
    payload: ConceptRecommendRequest,
    db: AsyncSession = Depends(get_db),
    actor: PhotoAlbumActor = Depends(get_optional_actor),
):
    """
    Analyze a Vietnamese or English event description in a single-shot AI call,
    extract canonical aesthetic tags, and return ranked eligible assets while
    strictly excluding all 'Others'-tagged and inactive assets (BR-09.1).
    """
    result = await ai_service.recommend_concepts(
        db=db,
        request=payload,
        actor=actor,
    )
    message = (
        "AI advisor is temporarily in fallback mode; showing curated matching assets."
        if result.fallback_used
        else "AI concept recommendations generated successfully."
    )
    return success_response(
        data=result.model_dump(mode="json"),
        message=message,
    )


@router.get("/refine", summary="Refine recommended assets by tags without calling AI")
async def refine_concept_assets_by_tags(
    theme: Optional[List[str]] = Query(default=None, description="Filter by theme tags"),
    mood: Optional[List[str]] = Query(default=None, description="Filter by mood tags"),
    color: Optional[List[str]] = Query(default=None, description="Filter by color tags"),
    asset_types: Optional[List[AssetType]] = Query(
        default=None, description="Optional asset type filter"
    ),
    limit: int = Query(default=20, ge=1, le=50, description="Maximum items to return"),
    db: AsyncSession = Depends(get_db),
    actor: PhotoAlbumActor = Depends(get_optional_actor),
):
    """
    Re-filter and re-rank eligible assets directly from the database using
    selected tags without invoking the Groq AI service (BR-09.2).
    """
    result = await ai_service.refine_by_tags(
        db=db,
        themes=theme,
        moods=mood,
        colors=color,
        asset_types=asset_types,
        limit=limit,
        actor=actor,
    )
    return success_response(
        data=result.model_dump(mode="json"),
        message="Refined recommendations retrieved successfully.",
    )


@router.get("/tags", summary="List canonical tag taxonomy and quick chips")
async def list_advisor_taxonomy():
    """Return canonical theme/mood/color vocabularies and preset quick-topic chips."""
    taxonomy = ai_service.get_taxonomy()
    return success_response(
        data=taxonomy.model_dump(mode="json"),
        message="AI advisor taxonomy retrieved successfully.",
    )
