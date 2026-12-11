"""Profile loading and validation for multi-topic, multi-source podcast configs.

Supports base + overlay inheritance (`extends`) and `${ENV_VAR}` placeholder
expansion so public profiles stay clean while private/exclusive personal feeds
live in gitignored `config/local/*.json` overlays.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

REQUIRED_TOP_KEYS = ("profileId", "show", "interests", "editorial", "voice", "sources")
ENV_VAR_RE = re.compile(r"\$\{([A-Z0-9_]+)(?::-([^}]*))?\}")


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = dict(base)
    for key, val in override.items():
        if key == "extends":
            continue
        if key == "sources" and isinstance(base.get(key), list) and isinstance(val, list):
            # Merge sources by id so a personal overlay can add or override private feeds cleanly
            by_id: dict[str, dict[str, Any]] = {}
            order: list[str] = []
            for item in base[key] + val:
                sid = str(item.get("id", ""))
                if sid not in by_id:
                    order.append(sid)
                by_id[sid] = item
            merged[key] = [by_id[sid] for sid in order]
        elif isinstance(merged.get(key), dict) and isinstance(val, dict):
            merged[key] = _deep_merge(merged[key], val)
        else:
            merged[key] = val
    return merged


def _expand_env(obj: Any) -> Any:
    if isinstance(obj, str):
        def _repl(match: re.Match[str]) -> str:
            var, default = match.group(1), match.group(2)
            return os.environ.get(var, default if default is not None else match.group(0))

        return ENV_VAR_RE.sub(_repl, obj)
    if isinstance(obj, list):
        return [_expand_env(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _expand_env(v) for k, v in obj.items()}
    return obj


def _load_raw_with_extends(path: Path, seen: set[Path]) -> dict[str, Any]:
    resolved = path.expanduser().resolve()
    if resolved in seen:
        raise ValueError(f"Circular profile extends detected: {resolved}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Profile not found: {resolved}")
    seen.add(resolved)
    data = json.loads(resolved.read_text(encoding="utf-8"))
    extends = data.get("extends")
    if extends:
        parent_path = (resolved.parent / str(extends)).resolve()
        parent_data = _load_raw_with_extends(parent_path, seen)
        data = _deep_merge(parent_data, data)
    return data


def load_profile(profile_path: str | Path) -> dict[str, Any]:
    path = Path(profile_path).expanduser().resolve()
    data = _expand_env(_load_raw_with_extends(path, set()))
    missing = [k for k in REQUIRED_TOP_KEYS if k not in data]
    if missing:
        raise ValueError(f"Profile {path} missing required keys: {missing}")

    editorial = data["editorial"]
    min_item = float(editorial.get("minItemDurationSec", 30))
    max_item = float(editorial.get("maxItemDurationSec", 180))
    max_total = float(editorial.get("maxTotalDurationSec", 1200))
    if min_item < 10 or min_item >= max_item:
        raise ValueError(f"Invalid item duration bounds: [{min_item}, {max_item}]")
    if max_total <= max_item:
        raise ValueError(f"maxTotalDurationSec ({max_total}) must exceed maxItemDurationSec ({max_item})")

    data["_profilePath"] = str(path)
    return data
