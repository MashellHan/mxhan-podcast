"""Core data models for source ingestion, editorial selection, scripts, and episodes."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class VideoAttachment:
    """Optional video metadata carried from upstream sources for Phase 2 overlap."""

    url: str
    poster_url: str | None = None
    duration_sec: float | None = None
    summary: str | None = None
    sha256: str | None = None


@dataclass
class SourceItem:
    """Normalized content unit produced by any pluggable source adapter."""

    id: str
    source_id: str
    source_type: str
    edition_date: str
    title: str
    summary: str
    category: str = ""
    why_it_matters: str = ""
    details: str = ""
    source_label: str = ""
    source_url: str = ""
    published_at: str = ""
    tags: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    exclusive: bool = False
    verified: bool = False
    is_deep_dive: bool = False
    video: VideoAttachment | None = None
    score: float = 0.0
    score_reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScriptSegment:
    """One editorial segment in an episode script (audio-only in Phase 1, audio/video in Phase 2)."""

    id: str
    kind: str  # "intro" | "topic" | "outro" | "video"
    title: str
    spoken_text: str
    speaker: str = "host"
    source_item_id: str | None = None
    source_url: str | None = None
    source_label: str | None = None
    category: str | None = None
    what_it_is: str | None = None
    problem_solved: str | None = None
    key_takeaway: str | None = None
    highlights: list[str] = field(default_factory=list)
    exclusive: bool = False
    # Phase 2 forward-compatible hooks (ignored when mode == "audio-only")
    video_ref: dict[str, Any] | None = None
    pause_after_ms: int = 550

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
