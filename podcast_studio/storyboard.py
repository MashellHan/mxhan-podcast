"""Multi-scene courseware storyboard contract, validation, and timestamp resolution.

Editorial authors declare a sequence of distinct visual `scenes` per segment in
`script.json`, so the stage dynamically switches between varied animations
(hero/metric, architecture flow, comparison, source chart/image, matrix,
checklist, callout) instead of staying on one static diagram.
"""

from __future__ import annotations

from typing import Any

SUPPORTED_SCENE_TYPES = frozenset(
    {"hero", "flow", "compare", "metrics", "matrix", "checklist", "media", "callout", "topics", "kol_quote"}
)
SUPPORTED_LEGACY_TEMPLATES = frozenset({"flow", "compare", "metrics", "checklist", "matrix"})


def _resolve_cue_window(
    item: dict[str, Any],
    idx: int,
    total_items: int,
    cues: list[dict[str, Any]],
    duration_sec: float,
) -> tuple[float, float]:
    if "startSec" in item and "endSec" in item:
        return round(float(item["startSec"]), 3), round(float(item["endSec"]), 3)
    n_cues = len(cues)
    if n_cues > 0 and "cueStart" in item:
        c_start = max(0, min(n_cues - 1, int(item["cueStart"])))
        c_end = max(c_start, min(n_cues - 1, int(item.get("cueEnd", c_start))))
        return round(float(cues[c_start]["startSec"]), 3), round(float(cues[c_end]["endSec"]), 3)
    if total_items > 0 and duration_sec > 0:
        slice_len = duration_sec / total_items
        return round(idx * slice_len, 3), round((idx + 1) * slice_len, 3)
    return 0.0, round(duration_sec, 3)


def _normalize_windows(items: list[dict[str, Any]], duration_sec: float) -> None:
    if not items:
        return
    items[0]["startSec"] = 0.0
    for i in range(len(items) - 1):
        next_start = items[i + 1]["startSec"]
        if items[i]["endSec"] < next_start:
            items[i]["endSec"] = next_start
    if duration_sec > 0:
        items[-1]["endSec"] = round(max(duration_sec, items[-1]["endSec"]), 3)


def resolve_storyboard_beats(
    storyboard: dict[str, Any] | None,
    cues: list[dict[str, Any]],
    duration_sec: float,
) -> dict[str, Any] | None:
    """Resolve either multi-scene `scenes` or legacy `beats` into audio timestamps."""
    if not storyboard:
        return None

    resolved = dict(storyboard)
    if isinstance(storyboard.get("scenes"), list) and storyboard["scenes"]:
        scenes = storyboard["scenes"]
        resolved_scenes: list[dict[str, Any]] = []
        for idx, sc in enumerate(scenes):
            item = dict(sc)
            st, ed = _resolve_cue_window(item, idx, len(scenes), cues, duration_sec)
            item["startSec"] = st
            item["endSec"] = ed
            item.setdefault("id", f"scene-{idx + 1}")
            resolved_scenes.append(item)
        _normalize_windows(resolved_scenes, duration_sec)
        resolved["scenes"] = resolved_scenes
        return resolved

    beats = storyboard.get("beats") or []
    resolved_beats: list[dict[str, Any]] = []
    for idx, beat in enumerate(beats):
        item = dict(beat)
        st, ed = _resolve_cue_window(item, idx, len(beats), cues, duration_sec)
        item["startSec"] = st
        item["endSec"] = ed
        item.setdefault("id", f"beat-{idx + 1}")
        item.setdefault("highlightNodes", [])
        item.setdefault("highlightEdges", [])
        resolved_beats.append(item)
    _normalize_windows(resolved_beats, duration_sec)
    resolved["beats"] = resolved_beats
    return resolved


def validate_storyboard(segment_id: str, storyboard: dict[str, Any] | None) -> list[str]:
    """Validate editorial storyboard schema (multi-scene v2 or legacy single-template v1)."""
    if not storyboard:
        return []
    errors: list[str] = []

    if "scenes" in storyboard:
        scenes = storyboard.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            errors.append(f"Segment '{segment_id}': storyboard 'scenes' must be a non-empty list")
            return errors
        for idx, sc in enumerate(scenes):
            st = sc.get("type")
            if st not in SUPPORTED_SCENE_TYPES:
                errors.append(
                    f"Segment '{segment_id}' scene[{idx}]: unsupported type '{st}' "
                    f"(expected one of {sorted(SUPPORTED_SCENE_TYPES)})"
                )
            if st == "flow" and not (sc.get("nodes") or []):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'flow' scene requires 'nodes'")
            if st == "compare" and (not sc.get("before") or not sc.get("after")):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'compare' scene requires 'before' and 'after'")
            if st == "media" and not sc.get("image"):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'media' scene requires 'image'")
            if st == "matrix" and not (sc.get("cards") or []):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'matrix' scene requires 'cards'")
            if st == "checklist" and not (sc.get("items") or []):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'checklist' scene requires 'items'")
            if st == "metrics" and not (sc.get("metrics") or []):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'metrics' scene requires 'metrics'")
            if st == "topics" and not (sc.get("topics") or []):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'topics' scene requires 'topics'")
            if st == "kol_quote" and not sc.get("quote"):
                errors.append(f"Segment '{segment_id}' scene[{idx}]: 'kol_quote' scene requires 'quote'")
        return errors

    tpl = storyboard.get("template")
    if tpl not in SUPPORTED_LEGACY_TEMPLATES:
        errors.append(
            f"Segment '{segment_id}': unsupported storyboard template '{tpl}' "
            f"(expected one of {sorted(SUPPORTED_LEGACY_TEMPLATES)})"
        )
    beats = storyboard.get("beats")
    if not isinstance(beats, list) or not beats:
        errors.append(f"Segment '{segment_id}': storyboard must define at least one beat")
    return errors
