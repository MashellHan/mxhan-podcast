"""Courseware storyboard contract, validation, and cue-to-timestamp resolution.

Editorial authors declare structured `storyboard` objects inside `script.json`
without writing frontend code. Engineering maintains the visual engine that
renders these declared templates (`flow`, `compare`, `metrics`, `checklist`,
`matrix`) synced to TTS sentence cues (`cues`).
"""

from __future__ import annotations

from typing import Any

SUPPORTED_VISUAL_TEMPLATES = frozenset({"flow", "compare", "metrics", "checklist", "matrix"})


def resolve_storyboard_beats(
    storyboard: dict[str, Any] | None,
    cues: list[dict[str, Any]],
    duration_sec: float,
) -> dict[str, Any] | None:
    """Resolve beat cue indices (`cueStart`/`cueEnd`) into exact audio timestamps."""
    if not storyboard:
        return None

    beats = storyboard.get("beats") or []
    resolved_beats: list[dict[str, Any]] = []
    n_beats = len(beats)
    n_cues = len(cues)

    for idx, beat in enumerate(beats):
        item = dict(beat)
        if "startSec" not in item or "endSec" not in item:
            if n_cues > 0 and "cueStart" in item:
                c_start = max(0, min(n_cues - 1, int(item["cueStart"])))
                c_end = max(c_start, min(n_cues - 1, int(item.get("cueEnd", c_start))))
                item["startSec"] = round(float(cues[c_start]["startSec"]), 3)
                item["endSec"] = round(float(cues[c_end]["endSec"]), 3)
            elif n_beats > 0 and duration_sec > 0:
                slice_len = duration_sec / n_beats
                item["startSec"] = round(idx * slice_len, 3)
                item["endSec"] = round((idx + 1) * slice_len, 3)
            else:
                item["startSec"] = 0.0
                item["endSec"] = round(duration_sec, 3)

        item.setdefault("id", f"beat-{idx + 1}")
        item.setdefault("highlightNodes", [])
        item.setdefault("highlightEdges", [])
        item.setdefault("dimNodes", [])
        resolved_beats.append(item)

    if resolved_beats:
        resolved_beats[0]["startSec"] = 0.0
        for i in range(len(resolved_beats) - 1):
            next_start = resolved_beats[i + 1]["startSec"]
            if resolved_beats[i]["endSec"] < next_start:
                resolved_beats[i]["endSec"] = next_start
        if duration_sec > 0:
            resolved_beats[-1]["endSec"] = round(max(duration_sec, resolved_beats[-1]["endSec"]), 3)

    resolved = dict(storyboard)
    resolved["beats"] = resolved_beats
    return resolved


def validate_storyboard(segment_id: str, storyboard: dict[str, Any] | None) -> list[str]:
    """Validate editorial storyboard schema so malformed slides fail early."""
    if not storyboard:
        return []
    errors: list[str] = []
    tpl = storyboard.get("template")
    if tpl not in SUPPORTED_VISUAL_TEMPLATES:
        errors.append(
            f"Segment '{segment_id}': unsupported storyboard template '{tpl}' "
            f"(expected one of {sorted(SUPPORTED_VISUAL_TEMPLATES)})"
        )
    beats = storyboard.get("beats")
    if not isinstance(beats, list) or not beats:
        errors.append(f"Segment '{segment_id}': storyboard must define at least one beat")
    else:
        for i, b in enumerate(beats):
            if not b.get("label"):
                errors.append(f"Segment '{segment_id}' beat[{i}]: missing 'label'")
            if not b.get("caption"):
                errors.append(f"Segment '{segment_id}' beat[{i}]: missing 'caption'")

    if tpl == "flow":
        nodes = storyboard.get("nodes") or []
        if not nodes:
            errors.append(f"Segment '{segment_id}': 'flow' storyboard requires non-empty 'nodes'")
        if len(nodes) > 8:
            errors.append(f"Segment '{segment_id}': 'flow' storyboard has {len(nodes)} nodes (max 8)")
    elif tpl == "compare":
        if not storyboard.get("before") or not storyboard.get("after"):
            errors.append(f"Segment '{segment_id}': 'compare' storyboard requires 'before' and 'after'")
    elif tpl == "metrics":
        if not (storyboard.get("metrics") or []):
            errors.append(f"Segment '{segment_id}': 'metrics' storyboard requires 'metrics'")
    elif tpl == "checklist":
        if not (storyboard.get("items") or []):
            errors.append(f"Segment '{segment_id}': 'checklist' storyboard requires 'items'")
    elif tpl == "matrix":
        if not (storyboard.get("cards") or []):
            errors.append(f"Segment '{segment_id}': 'matrix' storyboard requires 'cards'")

    return errors
