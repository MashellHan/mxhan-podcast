"""Profile loading and validation for multi-topic, multi-source podcast configs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REQUIRED_TOP_KEYS = ("profileId", "show", "interests", "editorial", "voice", "sources")


def load_profile(profile_path: str | Path) -> dict[str, Any]:
    path = Path(profile_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Profile not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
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
