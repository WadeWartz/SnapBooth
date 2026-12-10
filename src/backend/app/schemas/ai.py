"""
Pydantic schemas for the Backend AI Concept Advisor API (UC09).

Conforms to:
  specs/009-ai-concept-advisor/contracts/ai-advisor-schemas.json
  specs/009-ai-concept-advisor/data-model.md
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.asset import AssetItemResponse

AssetType = Literal["sticker", "frame", "filter", "background"]
FallbackReason = Literal[
    "ai_timeout",
    "ai_error",
    "ai_unconfigured",
    "no_direct_match",
]


def _normalize_tag_list(values: object, *, exclude_others: bool = False) -> List[str]:
    if not isinstance(values, list):
        return []
    seen: set[str] = set()
    cleaned: List[str] = []
    for raw in values:
        if not isinstance(raw, str):
            continue
        item = raw.strip().lower()
        if not item:
            continue
        if exclude_others and item == "others":
            continue
        if item not in seen:
            seen.add(item)
            cleaned.append(item)
    return cleaned


class ConceptRecommendRequest(BaseModel):
    """Incoming payload for POST /api/v1/ai/recommend."""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(
        ...,
        min_length=1,
        max_length=300,
        description="Natural-language event or aesthetic description (Vietnamese or English).",
    )
    asset_types: Optional[List[AssetType]] = Field(
        default=None,
        description="Optional filter restricting returned asset categories.",
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=50,
        description="Maximum number of recommended assets to return (1..50).",
    )

    @field_validator("prompt", mode="before")
    @classmethod
    def strip_prompt(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("asset_types", mode="after")
    @classmethod
    def deduplicate_asset_types(
        cls, value: Optional[List[AssetType]]
    ) -> Optional[List[AssetType]]:
        if value is None:
            return None
        deduped = list(dict.fromkeys(value))
        return deduped or None


class ExtractedConceptTags(BaseModel):
    """Normalized aesthetic intent tags extracted from a user prompt (never contains 'others')."""

    model_config = ConfigDict(extra="forbid")

    theme: List[str] = Field(default_factory=list)
    mood: List[str] = Field(default_factory=list)
    color: List[str] = Field(default_factory=list)

    @field_validator("theme", mode="before")
    @classmethod
    def clean_themes(cls, value: object) -> List[str]:
        return _normalize_tag_list(value, exclude_others=True)

    @field_validator("mood", mode="before")
    @classmethod
    def clean_moods(cls, value: object) -> List[str]:
        return _normalize_tag_list(value, exclude_others=False)

    @field_validator("color", mode="before")
    @classmethod
    def clean_colors(cls, value: object) -> List[str]:
        return _normalize_tag_list(value, exclude_others=False)


class RecommendedAssetItem(AssetItemResponse):
    """Single recommended graphic asset annotated with relevance score and matched tags."""

    match_score: int = Field(default=0, ge=0)
    matched_tags: List[str] = Field(default_factory=list)


class ConceptRecommendResponse(BaseModel):
    """Complete recommendation payload returned by /ai/recommend and /ai/refine."""

    prompt: str
    extracted_tags: ExtractedConceptTags
    items: List[RecommendedAssetItem]
    total: int = Field(..., ge=0)
    fallback_used: bool = False
    fallback_reason: Optional[FallbackReason] = None


class QuickChipItem(BaseModel):
    """Preset quick-topic chip for the AI Concept Advisor UI (State 1)."""

    label: str
    prompt: str
    theme: str


class TaxonomyResponse(BaseModel):
    """Canonical tag taxonomy and quick chips returned by GET /api/v1/ai/tags."""

    themes: List[str]
    moods: List[str]
    colors: List[str]
    quick_chips: List[QuickChipItem]
