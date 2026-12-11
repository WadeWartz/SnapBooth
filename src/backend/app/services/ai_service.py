"""
Backend AI Concept Advisor service (UC09).

Implements:
- Single-Shot intent extraction via Groq OpenAI-compatible REST API (httpx AsyncClient)
- Controlled tag taxonomy normalization (theme, mood, color)
- In-memory TTL cache for repeated prompts and quick chips (BR-09.2)
- Strict 100% exclusion of "Others" and inactive assets (BR-09.1)
- Deterministic relevance scoring (theme +3, mood +2, color +1)
- Resilient Vietnamese/English keyword fallback & general celebration fallback
- Host/Event ownership scoping for private custom assets (FR-012)
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Dict, List, Optional, Sequence, Tuple

import httpx
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import PhotoAlbumActor
from app.models.asset import Asset
from app.models.event import Event
from app.models.user import User
from app.schemas.ai import (
    AssetType,
    ConceptRecommendRequest,
    ConceptRecommendResponse,
    ExtractedConceptTags,
    FallbackReason,
    QuickChipItem,
    RecommendedAssetItem,
    TaxonomyResponse,
)
from app.schemas.asset import AssetTags

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Controlled Vocabulary & Quick Chips
# ---------------------------------------------------------------------------

CANONICAL_THEMES: Tuple[str, ...] = (
    "wedding",
    "graduation",
    "birthday",
    "party",
    "retro",
    "tet",
    "corporate",
    "romantic",
    "travel",
)

CANONICAL_MOODS: Tuple[str, ...] = (
    "fun",
    "youth",
    "vibrant",
    "romantic",
    "vintage",
    "classic",
    "elegant",
    "cute",
    "minimal",
    "glam",
)

CANONICAL_COLORS: Tuple[str, ...] = (
    "bright",
    "pastel",
    "warm",
    "gold",
    "white",
    "pink",
    "blue",
    "neon",
    "monochrome",
)

QUICK_CHIPS: Tuple[QuickChipItem, ...] = (
    QuickChipItem(
        label="#Graduation",
        prompt="Tiệc kỷ yếu tốt nghiệp vui vẻ trẻ trung",
        theme="graduation",
    ),
    QuickChipItem(
        label="#Wedding",
        prompt="Đám cưới lãng mạn sang trọng nhẹ nhàng",
        theme="wedding",
    ),
    QuickChipItem(
        label="#Birthday",
        prompt="Tiệc sinh nhật dễ thương rực rỡ vui nhộn",
        theme="birthday",
    ),
    QuickChipItem(
        label="#Retro 90s",
        prompt="Phong cách retro 90s cổ điển hoài niệm",
        theme="retro",
    ),
    QuickChipItem(
        label="#Tết",
        prompt="Tiệc đón Tết Nguyên Đán ấm áp rực rỡ sắc vàng",
        theme="tet",
    ),
)

_THEME_SET = frozenset(CANONICAL_THEMES)
_MOOD_SET = frozenset(CANONICAL_MOODS)
_COLOR_SET = frozenset(CANONICAL_COLORS)

# Synonym / alias normalization maps for LLM output resilience
_THEME_ALIASES: Dict[str, str] = {
    "grad": "graduation",
    "yearbook": "graduation",
    "university": "graduation",
    "commencement": "graduation",
    "prom": "graduation",
    "marriage": "wedding",
    "bridal": "wedding",
    "anniversary": "romantic",
    "love": "romantic",
    "valentine": "romantic",
    "bday": "birthday",
    "celebration": "party",
    "festival": "party",
    "gala": "corporate",
    "conference": "corporate",
    "company": "corporate",
    "business": "corporate",
    "90s": "retro",
    "vintage": "retro",
    "y2k": "retro",
    "cyberpunk": "retro",
    "lunar new year": "tet",
    "new year": "tet",
    "spring": "tet",
    "vacation": "travel",
    "summer": "travel",
    "beach": "travel",
    "trip": "travel",
}

_MOOD_ALIASES: Dict[str, str] = {
    "happy": "fun",
    "joyful": "fun",
    "cheerful": "fun",
    "playful": "fun",
    "young": "youth",
    "youthful": "youth",
    "energetic": "vibrant",
    "lively": "vibrant",
    "excited": "vibrant",
    "nostalgic": "vintage",
    "retro": "vintage",
    "timeless": "classic",
    "luxury": "elegant",
    "classy": "elegant",
    "sophisticated": "elegant",
    "formal": "elegant",
    "sweet": "cute",
    "adorable": "cute",
    "clean": "minimal",
    "simple": "minimal",
    "glamorous": "glam",
    "sparkle": "glam",
    "sweetheart": "romantic",
}

_COLOR_ALIASES: Dict[str, str] = {
    "yellow": "gold",
    "golden": "gold",
    "red": "warm",
    "orange": "warm",
    "cream": "white",
    "ivory": "white",
    "rose": "pink",
    "blush": "pink",
    "cyan": "blue",
    "navy": "blue",
    "black": "monochrome",
    "bw": "monochrome",
    "black and white": "monochrome",
    "silver": "white",
    "colorful": "bright",
    "vivid": "bright",
}

# Deterministic Vietnamese & English keyword fallback dictionary
_THEME_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "graduation": ("kỷ yếu", "ky yeu", "tốt nghiệp", "tot nghiep", "ra trường", "đại học", "graduation", "yearbook", "class of"),
    "wedding": ("đám cưới", "dam cuoi", "tiệc cưới", "tiec cuoi", "cô dâu", "chú rể", "wedding", "bridal", "marry"),
    "birthday": ("sinh nhật", "sinh nhat", "bánh kem", "birthday", "bday"),
    "retro": ("retro", "90s", "80s", "cổ điển", "co dien", "hoài niệm", "hoai niem", "vintage", "film", "y2k", "cyberpunk"),
    "tet": ("tết", "tet", "xuân", "xuan", "lì xì", "li xi", "hoa mai", "hoa đào", "năm mới", "lunar"),
    "corporate": ("công ty", "cong ty", "doanh nghiệp", "hội nghị", "gala", "corporate", "company", "conference", "year end"),
    "romantic": ("lãng mạn", "lang man", "tình yêu", "tinh yeu", "valentine", "kỷ niệm", "romantic", "couple", "love"),
    "travel": ("du lịch", "du lich", "mùa hè", "mua he", "biển", "bien", "travel", "summer", "vacation", "trip"),
    "party": ("tiệc", "tiec", "vui chơi", "party", "celebration", "nightout", "quẩy"),
}

_MOOD_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "fun": ("vui vẻ", "vui ve", "vui nhộn", "vui nhon", "hài hước", "fun", "happy", "joyful", "playful"),
    "youth": ("trẻ trung", "tre trung", "năng động", "nang dong", "thanh xuân", "thanh xuan", "youth", "young"),
    "vibrant": ("sôi động", "soi dong", "bùng nổ", "vibrant", "energetic", "neon"),
    "romantic": ("lãng mạn", "lang man", "ngọt ngào", "ngot ngao", "nhẹ nhàng", "nhe nhang", "romantic", "sweet"),
    "vintage": ("cổ điển", "co dien", "hoài cổ", "hoài niệm", "vintage", "nostalgic", "retro"),
    "classic": ("truyền thống", "truyen thong", "kinh điển", "classic", "timeless"),
    "elegant": ("sang trọng", "sang trong", "thanh lịch", "thanh lich", "trang trọng", "elegant", "luxury", "formal"),
    "cute": ("dễ thương", "de thuong", "đáng yêu", "cute", "kawaii", "adorable"),
    "minimal": ("tối giản", "toi gian", "đơn giản", "minimal", "clean", "simple"),
    "glam": ("lấp lánh", "lap lanh", "lộng lẫy", "glam", "sparkle", "gala"),
}

_COLOR_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "bright": ("rực rỡ", "ruc ro", "tươi sáng", "tuoi sang", "bright", "colorful"),
    "pastel": ("pastel", "nhẹ nhàng", "nhe nhang", "dịu", "soft"),
    "warm": ("ấm áp", "am ap", "đỏ", "cam", "warm", "red", "autumn"),
    "gold": ("vàng", "vang", "ánh kim", "gold", "golden"),
    "white": ("trắng", "trang", "tinh khôi", "white", "ivory"),
    "pink": ("hồng", "hong", "pink", "blush", "rose"),
    "blue": ("xanh dương", "xanh biển", "blue", "ocean", "sky"),
    "neon": ("neon", "cyberpunk", "phát sáng"),
    "monochrome": ("đen trắng", "den trang", "trắng đen", "monochrome", "black and white"),
}

THEME_WEIGHT = 3
MOOD_WEIGHT = 2
COLOR_WEIGHT = 1

_SYSTEM_PROMPT = (
    "You are SnapBooth's single-shot aesthetic intent extractor for event photobooths. "
    "Given a Vietnamese or English description of an event or style, return ONLY a valid JSON object "
    "with exact keys: 'theme', 'mood', 'color'. Each key maps to an array of lowercase English strings "
    "chosen STRICTLY from these allowed vocabularies:\n"
    f"- theme (max 3): {', '.join(CANONICAL_THEMES)}\n"
    f"- mood (max 4): {', '.join(CANONICAL_MOODS)}\n"
    f"- color (max 3): {', '.join(CANONICAL_COLORS)}\n"
    "NEVER output 'Others' or 'others'. If the prompt is nonsensical or unrelated to any event theme, "
    "return empty arrays: {\"theme\": [], \"mood\": [], \"color\": []}."
)


class GroqUnconfiguredError(RuntimeError):
    """Raised when GROQ_API_KEY is missing or still set to a placeholder."""


# ---------------------------------------------------------------------------
# In-Memory TTL Cache (LRU, max 256 entries, 10 minutes TTL)
# ---------------------------------------------------------------------------


class _PromptTagCache:
    """Lightweight in-memory TTL + LRU cache for normalized prompt extractions."""

    def __init__(self, max_size: int = 256, ttl_seconds: float = 600.0) -> None:
        self._max_size = max_size
        self._ttl_seconds = ttl_seconds
        self._store: OrderedDict[str, Tuple[float, ExtractedConceptTags]] = OrderedDict()

    def get(self, key: str) -> Optional[ExtractedConceptTags]:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, tags = entry
        if time.monotonic() >= expires_at:
            self._store.pop(key, None)
            return None
        self._store.move_to_end(key)
        return tags.model_copy(deep=True)

    def set(self, key: str, tags: ExtractedConceptTags) -> None:
        self._store[key] = (time.monotonic() + self._ttl_seconds, tags.model_copy(deep=True))
        self._store.move_to_end(key)
        while len(self._store) > self._max_size:
            self._store.popitem(last=False)

    def clear(self) -> None:
        self._store.clear()


_prompt_cache = _PromptTagCache()


def clear_prompt_cache() -> None:
    """Clear the in-memory prompt extraction cache (used by tests/admin ops)."""
    _prompt_cache.clear()


# ---------------------------------------------------------------------------
# Taxonomy & Normalization Helpers
# ---------------------------------------------------------------------------


def get_taxonomy() -> TaxonomyResponse:
    """Return canonical vocabulary lists and preset quick chips."""
    return TaxonomyResponse(
        themes=list(CANONICAL_THEMES),
        moods=list(CANONICAL_MOODS),
        colors=list(CANONICAL_COLORS),
        quick_chips=list(QUICK_CHIPS),
    )


def _canonicalize_dimension(
    raw_values: object,
    allowed: frozenset[str],
    aliases: Dict[str, str],
    max_items: int,
    *,
    exclude_others: bool = False,
) -> List[str]:
    if not isinstance(raw_values, list):
        return []
    seen: set[str] = set()
    result: List[str] = []
    for raw in raw_values:
        if not isinstance(raw, str):
            continue
        token = raw.strip().lower()
        if not token:
            continue
        if exclude_others and token == "others":
            continue
        mapped = token if token in allowed else aliases.get(token)
        if not mapped or mapped not in allowed:
            continue
        if mapped not in seen:
            seen.add(mapped)
            result.append(mapped)
            if len(result) >= max_items:
                break
    return result


def normalize_extracted_tags(raw: object) -> ExtractedConceptTags:
    """Normalize raw JSON dict into strict canonical ExtractedConceptTags (never 'others')."""
    if not isinstance(raw, dict):
        return ExtractedConceptTags()

    themes = _canonicalize_dimension(
        raw.get("theme"), _THEME_SET, _THEME_ALIASES, max_items=3, exclude_others=True
    )
    moods = _canonicalize_dimension(
        raw.get("mood"), _MOOD_SET, _MOOD_ALIASES, max_items=4
    )
    colors = _canonicalize_dimension(
        raw.get("color"), _COLOR_SET, _COLOR_ALIASES, max_items=3
    )
    return ExtractedConceptTags(theme=themes, mood=moods, color=colors)


def extract_tags_by_keywords(prompt: str) -> ExtractedConceptTags:
    """Deterministic Vietnamese & English keyword matcher used during AI fallback."""
    text = prompt.strip().lower()
    themes = [
        tag for tag, kws in _THEME_KEYWORDS.items() if any(kw in text for kw in kws)
    ][:3]
    moods = [
        tag for tag, kws in _MOOD_KEYWORDS.items() if any(kw in text for kw in kws)
    ][:4]
    colors = [
        tag for tag, kws in _COLOR_KEYWORDS.items() if any(kw in text for kw in kws)
    ][:3]
    return ExtractedConceptTags(theme=themes, mood=moods, color=colors)


# ---------------------------------------------------------------------------
# Single-Shot Groq API Extraction
# ---------------------------------------------------------------------------


def _is_groq_configured() -> bool:
    key = (settings.GROQ_API_KEY or "").strip()
    return bool(key) and not key.lower().startswith("your_")


async def extract_tags_with_groq(prompt: str) -> ExtractedConceptTags:
    """Execute exactly one single-shot JSON extraction call to Groq API."""
    if not _is_groq_configured():
        raise GroqUnconfiguredError("GROQ_API_KEY is not configured.")

    url = f"{settings.GROQ_API_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": settings.GROQ_MODEL,
        "response_format": {"type": "json_object"},
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=settings.GROQ_TIMEOUT_SECONDS) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()

    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Groq response contained no choices.")

    content = choices[0].get("message", {}).get("content", "")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Groq response content was empty.")

    parsed = json.loads(content)
    if not isinstance(parsed, dict):
        raise ValueError("Groq JSON payload was not an object.")

    return normalize_extracted_tags(parsed)


# ---------------------------------------------------------------------------
# Eligibility Guard (BR-09.1), Ownership Scoping (FR-012) & Scoring Engine
# ---------------------------------------------------------------------------


def is_eligible_for_ai(asset: Asset) -> bool:
    """
    Hard guard enforcing BR-09.1:
    - Asset must be active (`is_active is True`).
    - Asset must have at least one non-empty `theme` tag.
    - Asset's `theme` list MUST NOT contain "Others" (case-insensitive).
    """
    if not asset.is_active:
        return False
    tags = asset.tags if isinstance(asset.tags, dict) else {}
    themes = tags.get("theme")
    if not isinstance(themes, list) or not themes:
        return False
    normalized_themes = [
        t.strip().lower() for t in themes if isinstance(t, str) and t.strip()
    ]
    if not normalized_themes:
        return False
    return "others" not in normalized_themes


async def resolve_scoped_host_id(
    db: AsyncSession,
    actor: Optional[PhotoAlbumActor],
) -> Optional[uuid.UUID]:
    """Resolve the host UUID whose private assets are visible to this actor."""
    if actor is None:
        return None
    if actor.user is not None:
        return actor.user.id
    if actor.guest is not None:
        try:
            event_uuid = uuid.UUID(str(actor.guest.event_id))
        except ValueError:
            return None
        result = await db.execute(
            select(Event.host_id).where(
                Event.id == event_uuid,
                Event.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()
    return None


async def fetch_eligible_assets(
    db: AsyncSession,
    actor: Optional[PhotoAlbumActor] = None,
    asset_types: Optional[Sequence[AssetType]] = None,
) -> List[Asset]:
    """Query active, ownership-scoped assets and apply the strict BR-09.1 filter."""
    scoped_host_id = await resolve_scoped_host_id(db, actor)

    query = select(Asset).where(Asset.is_active.is_(True))

    admin_ids = select(User.id).where(User.role == "admin")
    shared_filter = or_(
        Asset.is_system.is_(True),
        Asset.created_by.in_(admin_ids),
    )

    if scoped_host_id is not None:
        query = query.where(
            or_(
                shared_filter,
                Asset.created_by == scoped_host_id,
            )
        )
    else:
        query = query.where(shared_filter)

    if asset_types:
        query = query.where(Asset.type.in_(list(asset_types)))

    result = await db.execute(query)
    rows = result.scalars().all()
    return [asset for asset in rows if is_eligible_for_ai(asset)]


def _asset_timestamp(asset: Asset) -> float:
    created_at = asset.created_at
    if created_at is None:
        return 0.0
    if isinstance(created_at, datetime):
        if created_at.tzinfo is None:
            return created_at.replace(tzinfo=timezone.utc).timestamp()
        return created_at.timestamp()
    return 0.0


def _to_recommended_item(
    asset: Asset,
    match_score: int,
    matched_tags: List[str],
) -> RecommendedAssetItem:
    raw_tags = asset.tags if isinstance(asset.tags, dict) else {}
    return RecommendedAssetItem(
        id=asset.id,
        name=asset.name,
        type=asset.type,
        file_url=asset.file_url,
        preview_url=asset.preview_url,
        tags=AssetTags(**raw_tags),
        is_system=asset.is_system,
        is_active=asset.is_active,
        created_by=asset.created_by,
        created_at=asset.created_at,
        match_score=match_score,
        matched_tags=matched_tags,
    )


def _select_fallback_assets(
    eligible_assets: Sequence[Asset],
    limit: int,
) -> List[RecommendedAssetItem]:
    """Select general celebration ('party') / newest eligible assets when no direct match exists."""
    def sort_key(asset: Asset) -> Tuple[int, float]:
        tags = asset.tags if isinstance(asset.tags, dict) else {}
        themes = {
            t.strip().lower()
            for t in (tags.get("theme") or [])
            if isinstance(t, str)
        }
        is_party = 1 if "party" in themes else 0
        return (is_party, _asset_timestamp(asset))

    ordered = sorted(eligible_assets, key=sort_key, reverse=True)[:limit]
    return [_to_recommended_item(asset, match_score=0, matched_tags=[]) for asset in ordered]


def score_and_rank_assets(
    eligible_assets: Sequence[Asset],
    tags: ExtractedConceptTags,
    limit: int,
) -> Tuple[List[RecommendedAssetItem], bool]:
    """
    Score eligible assets deterministically:
    - theme match: +3 each
    - mood match:  +2 each
    - color match: +1 each

    Returns ``(items, used_no_match_fallback)``.
    """
    target_themes = set(tags.theme)
    target_moods = set(tags.mood)
    target_colors = set(tags.color)

    scored: List[Tuple[int, float, Asset, List[str]]] = []

    for asset in eligible_assets:
        raw_tags = asset.tags if isinstance(asset.tags, dict) else {}
        asset_themes = {
            t.strip().lower()
            for t in (raw_tags.get("theme") or [])
            if isinstance(t, str) and t.strip()
        }
        asset_moods = {
            m.strip().lower()
            for m in (raw_tags.get("mood") or [])
            if isinstance(m, str) and m.strip()
        }
        asset_colors = {
            c.strip().lower()
            for c in (raw_tags.get("color") or [])
            if isinstance(c, str) and c.strip()
        }

        matched_themes = sorted(target_themes & asset_themes)
        matched_moods = sorted(target_moods & asset_moods)
        matched_colors = sorted(target_colors & asset_colors)

        score = (
            len(matched_themes) * THEME_WEIGHT
            + len(matched_moods) * MOOD_WEIGHT
            + len(matched_colors) * COLOR_WEIGHT
        )
        if score > 0:
            matched = matched_themes + matched_moods + matched_colors
            scored.append((score, _asset_timestamp(asset), asset, matched))

    if scored:
        scored.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)
        items = [
            _to_recommended_item(asset, match_score=score, matched_tags=matched)
            for score, _ts, asset, matched in scored[:limit]
        ]
        return items, False

    return _select_fallback_assets(eligible_assets, limit=limit), True


# ---------------------------------------------------------------------------
# Public Orchestration Functions
# ---------------------------------------------------------------------------


async def recommend_concepts(
    db: AsyncSession,
    request: ConceptRecommendRequest,
    actor: Optional[PhotoAlbumActor] = None,
) -> ConceptRecommendResponse:
    """Execute the full single-shot AI Concept Advisor recommendation pipeline."""
    normalized_prompt = request.prompt.strip()
    cache_key = normalized_prompt.lower()

    fallback_used = False
    fallback_reason: Optional[FallbackReason] = None

    cached_tags = _prompt_cache.get(cache_key)
    if cached_tags is not None:
        extracted_tags = cached_tags
    else:
        try:
            extracted_tags = await extract_tags_with_groq(normalized_prompt)
            if extracted_tags.theme or extracted_tags.mood or extracted_tags.color:
                _prompt_cache.set(cache_key, extracted_tags)
        except GroqUnconfiguredError:
            fallback_used = True
            fallback_reason = "ai_unconfigured"
            extracted_tags = extract_tags_by_keywords(normalized_prompt)
        except httpx.TimeoutException:
            logger.warning("Groq AI extraction timed out after %.1fs; falling back.", settings.GROQ_TIMEOUT_SECONDS)
            fallback_used = True
            fallback_reason = "ai_timeout"
            extracted_tags = extract_tags_by_keywords(normalized_prompt)
        except (httpx.HTTPError, json.JSONDecodeError, ValueError, KeyError) as exc:
            logger.warning("Groq AI extraction failed (%s); falling back.", type(exc).__name__)
            fallback_used = True
            fallback_reason = "ai_error"
            extracted_tags = extract_tags_by_keywords(normalized_prompt)

    eligible_assets = await fetch_eligible_assets(
        db=db,
        actor=actor,
        asset_types=request.asset_types,
    )

    items, no_direct_match = score_and_rank_assets(
        eligible_assets=eligible_assets,
        tags=extracted_tags,
        limit=request.limit,
    )

    if no_direct_match and not fallback_used:
        fallback_used = True
        fallback_reason = "no_direct_match"

    return ConceptRecommendResponse(
        prompt=normalized_prompt,
        extracted_tags=extracted_tags,
        items=items,
        total=len(items),
        fallback_used=fallback_used,
        fallback_reason=fallback_reason,
    )


async def refine_by_tags(
    db: AsyncSession,
    *,
    themes: Optional[List[str]] = None,
    moods: Optional[List[str]] = None,
    colors: Optional[List[str]] = None,
    asset_types: Optional[List[AssetType]] = None,
    limit: int = 20,
    actor: Optional[PhotoAlbumActor] = None,
) -> ConceptRecommendResponse:
    """
    Client-side tag switching refinement (BR-09.2).
    Queries and ranks eligible assets directly without calling Groq API.
    """
    requested_tags = ExtractedConceptTags(
        theme=themes or [],
        mood=moods or [],
        color=colors or [],
    )
    has_filters = bool(requested_tags.theme or requested_tags.mood or requested_tags.color)

    eligible_assets = await fetch_eligible_assets(
        db=db,
        actor=actor,
        asset_types=asset_types,
    )

    if has_filters:
        items, no_direct_match = score_and_rank_assets(
            eligible_assets=eligible_assets,
            tags=requested_tags,
            limit=limit,
        )
        fallback_used = no_direct_match
        fallback_reason: Optional[FallbackReason] = "no_direct_match" if no_direct_match else None
    else:
        items = _select_fallback_assets(eligible_assets, limit=limit)
        fallback_used = False
        fallback_reason = None

    summary_tokens = requested_tags.theme + requested_tags.mood + requested_tags.color
    prompt_label = " ".join(f"#{t}" for t in summary_tokens)

    return ConceptRecommendResponse(
        prompt=prompt_label,
        extracted_tags=requested_tags,
        items=items,
        total=len(items),
        fallback_used=fallback_used,
        fallback_reason=fallback_reason,
    )
