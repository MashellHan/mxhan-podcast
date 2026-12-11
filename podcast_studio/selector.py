"""Configurable editorial selector that ranks and filters candidate source items."""

from __future__ import annotations

import re
from typing import Any

from podcast_studio.models import SourceItem


def _norm_key(title: str) -> str:
    cleaned = re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff]+", "", title.lower())
    return cleaned[:28]


def select_candidates(items: list[SourceItem], profile: dict[str, Any]) -> tuple[list[SourceItem], list[SourceItem]]:
    """Score, filter, deduplicate, and select top editorial topics according to profile interests."""
    interests = profile.get("interests", {})
    keywords = [kw.lower() for kw in interests.get("focusKeywords", [])]
    excludes = [ex.lower() for ex in interests.get("excludePatterns", [])]
    editorial = profile.get("editorial", {})
    max_items = int(editorial.get("maxItems", 8))

    scored: list[SourceItem] = []
    rejected: list[SourceItem] = []

    for item in items:
        haystack = " ".join([item.title, item.summary, item.why_it_matters, item.category, " ".join(item.tags)]).lower()
        if any(ex and ex in haystack for ex in excludes):
            item.score = -1.0
            item.score_reasons = ["excluded_by_pattern"]
            rejected.append(item)
            continue

        score = 10.0 * float(item.metrics.get("sourceWeight", 1.0))
        reasons: list[str] = []

        if item.exclusive:
            score += 4.0
            reasons.append("exclusive_source")
        if item.is_deep_dive:
            score += 8.0
            reasons.append("deep_dive_or_lead")
        if item.metrics.get("tested"):
            score += 6.0
            reasons.append("hands_on_verified")
        if item.metrics.get("attribution") == "primary":
            score += 3.0
            reasons.append("primary_source")
        if item.video is not None:
            score += 2.5
            reasons.append("has_video_candidate")

        daily_stars = item.metrics.get("dailyStarIncrease")
        if isinstance(daily_stars, (int, float)) and daily_stars >= 400:
            score += min(5.0, daily_stars / 300.0)
            reasons.append(f"trending_+{int(daily_stars)}_stars")

        matched_kws = [kw for kw in keywords if kw in haystack]
        if matched_kws:
            score += min(6.0, len(matched_kws) * 1.2)
            reasons.append(f"keywords({','.join(matched_kws[:4])})")

        if len(item.summary) >= 80 and item.why_it_matters:
            score += 2.0
            reasons.append("rich_context")

        item.score = round(score, 2)
        item.score_reasons = reasons
        scored.append(item)

    scored.sort(key=lambda x: (-x.score, x.id))

    selected: list[SourceItem] = []
    seen_keys: set[str] = set()
    for item in scored:
        key = _norm_key(item.title)
        if key in seen_keys:
            item.score_reasons.append("deduplicated")
            rejected.append(item)
            continue
        if len(selected) < max_items:
            seen_keys.add(key)
            selected.append(item)
        else:
            rejected.append(item)

    return selected, rejected
