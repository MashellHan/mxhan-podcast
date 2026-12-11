"""Pluggable source adapters: Daily X, GitHub Managed, RSS/Atom, and generic JSON."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as StdET  # nosec B405 - guarded by _parse_safe_xml

from podcast_studio.models import SourceItem, VideoAttachment

try:
    from defusedxml import ElementTree as SafeET
except ImportError:  # pragma: no cover - fallback when defusedxml is absent offline
    SafeET = None


def _parse_safe_xml(xml_bytes: bytes) -> Any:
    """Parse external RSS/Atom XML safely, rejecting DTD/ENTITY payloads."""
    if SafeET is not None:
        return SafeET.fromstring(xml_bytes)
    head = xml_bytes[:4096].upper()
    if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
        raise ValueError("Unsafe XML payload containing DOCTYPE/ENTITY declarations rejected")
    return StdET.fromstring(xml_bytes)  # nosec B314 - DOCTYPE/ENTITY explicitly rejected above

AdapterFn = Callable[[dict[str, Any], str], list[SourceItem]]
ADAPTER_REGISTRY: dict[str, AdapterFn] = {}


def register_adapter(source_type: str) -> Callable[[AdapterFn], AdapterFn]:
    def decorator(fn: AdapterFn) -> AdapterFn:
        ADAPTER_REGISTRY[source_type] = fn
        return fn

    return decorator


def _latest_edition_file(directory: Path, edition_date: str | None) -> Path:
    if edition_date:
        target = directory / f"{edition_date}.json"
        if target.is_file():
            return target
        raise FileNotFoundError(f"Edition {edition_date} not found in {directory}")
    files = sorted(p for p in directory.glob("????-??-??.json") if p.is_file())
    if not files:
        raise FileNotFoundError(f"No edition JSON files found in {directory}")
    return files[-1]


@register_adapter("xreport_daily_x")
def load_xreport_daily_x(source_cfg: dict[str, Any], edition_date: str) -> list[SourceItem]:
    cfg = source_cfg["config"]
    editions_dir = Path(cfg["editionsDir"]).expanduser()
    edition_file = _latest_edition_file(editions_dir, edition_date)
    raw = json.loads(edition_file.read_text(encoding="utf-8"))

    media_map: dict[str, Any] = {}
    media_file = cfg.get("mediaFile")
    if media_file and Path(media_file).expanduser().is_file():
        media_map = json.loads(Path(media_file).expanduser().read_text(encoding="utf-8"))

    date_str = raw.get("date", edition_file.stem)
    items: list[SourceItem] = []
    for idx, entry in enumerate(raw.get("items", []), start=1):
        entry_id = str(entry.get("id") or f"x-{idx:02d}")
        video_att: VideoAttachment | None = None
        media_entry = media_map.get(entry_id)
        if isinstance(media_entry, dict):
            for m in media_entry.get("media", []) or []:
                if isinstance(m, dict) and m.get("type") == "video" and m.get("localPath"):
                    video_att = VideoAttachment(
                        url=str(m["localPath"]),
                        poster_url=m.get("posterLocalPath"),
                        duration_sec=m.get("durationSec"),
                        summary=entry.get("title"),
                    )
                    break

        attribution = entry.get("attribution", "")
        items.append(
            SourceItem(
                id=f"x:{entry_id}",
                source_id=source_cfg["id"],
                source_type="xreport_daily_x",
                edition_date=date_str,
                title=entry.get("title", "").strip(),
                summary=entry.get("summary", "").strip(),
                category=entry.get("category", "").strip(),
                why_it_matters=entry.get("whyItMatters", "").strip(),
                details=entry.get("verificationNote", "").strip(),
                source_label=entry.get("sourceLabel", "").strip(),
                source_url=entry.get("sourceUrl", "").strip(),
                published_at=entry.get("sourcePublishedAt", "").strip(),
                tags=[t for t in [entry.get("category", ""), attribution] if t],
                metrics={"attribution": attribution, "selectionBasis": entry.get("selectionBasis", "")},
                verified=bool(entry.get("verificationNote")),
                is_deep_dive=("主打推荐" in str(entry.get("selectionBasis", ""))),
                video=video_att,
            )
        )
    return items


@register_adapter("xreport_github_managed")
def load_xreport_github_managed(source_cfg: dict[str, Any], edition_date: str) -> list[SourceItem]:
    cfg = source_cfg["config"]
    editions_dir = Path(cfg["editionsDir"]).expanduser()
    edition_file = _latest_edition_file(editions_dir, edition_date)
    raw = json.loads(edition_file.read_text(encoding="utf-8"))
    date_str = raw.get("editionKey", edition_file.stem)

    videos_by_repo: dict[str, dict[str, Any]] = {}
    videos_file = cfg.get("videosFile")
    if videos_file and Path(videos_file).expanduser().is_file():
        for v in json.loads(Path(videos_file).expanduser().read_text(encoding="utf-8")):
            if v.get("editionKey") == date_str and v.get("repoFullName"):
                videos_by_repo[str(v["repoFullName"]).lower()] = v

    items: list[SourceItem] = []
    for idx, proj in enumerate(raw.get("projects", []), start=1):
        repo = str(proj.get("repo", "")).strip()
        sections = proj.get("sections") or []
        section_map = {str(s.get("id", "")): str(s.get("body", "")).strip() for s in sections if isinstance(s, dict)}
        what_text = section_map.get("what") or str(proj.get("what") or proj.get("summary") or "").strip()
        problem_text = str(proj.get("problem") or "").strip()
        features_text = str(proj.get("features") or "").strip()
        judgment = section_map.get("judgment") or str(proj.get("judgment") or section_map.get("selection") or "").strip()
        boundaries = section_map.get("boundaries") or str(proj.get("limits") or "").strip()
        summary_text = str(proj.get("summary") or "").strip() or " ".join(p for p in [what_text, problem_text] if p)
        details_parts = [p for p in [what_text, problem_text, features_text, boundaries, judgment] if p]

        test_obj = proj.get("test") if isinstance(proj.get("test"), dict) else {}
        is_tested = bool(proj.get("tested")) or (test_obj.get("status") == "passed")
        v_raw = videos_by_repo.get(repo.lower())
        video_att = None
        if v_raw and v_raw.get("videoUrl"):
            video_att = VideoAttachment(
                url=str(v_raw["videoUrl"]),
                poster_url=v_raw.get("posterUrl"),
                duration_sec=float(v_raw["durationSec"]) if v_raw.get("durationSec") else None,
                summary=v_raw.get("summary"),
                sha256=v_raw.get("videoSha256"),
            )

        items.append(
            SourceItem(
                id=f"gh:{repo or idx}",
                source_id=source_cfg["id"],
                source_type="xreport_github_managed",
                edition_date=date_str,
                title=proj.get("title", "").strip(),
                summary=summary_text,
                category="GitHub 开源深测" if is_tested else "GitHub 热门项目",
                why_it_matters=judgment,
                details="\n\n".join(details_parts),
                source_label=f"GitHub · {repo}" if repo else "GitHub",
                source_url=f"https://github.com/{repo}" if repo else "",
                published_at=date_str,
                tags=["GitHub", "开源", "实测通过" if is_tested else "资料介绍"],
                metrics={
                    "repo": repo,
                    "version": proj.get("version"),
                    "tested": is_tested,
                    "stars": v_raw.get("repoStars") if v_raw else None,
                    "dailyStarIncrease": v_raw.get("dailyStarIncrease") if v_raw else None,
                },
                verified=True,
                is_deep_dive=is_tested,
                video=video_att,
            )
        )
    return items


@register_adapter("rss_feed")
def load_rss_feed(source_cfg: dict[str, Any], edition_date: str) -> list[SourceItem]:
    """Generic RSS/Atom source adapter for crypto, finance, politics, tech blogs, etc."""
    cfg = source_cfg["config"]
    url = str(cfg["url"]).strip()
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"RSS source URL must use http/https with a host: {url!r}")
    limit = int(cfg.get("limit", 15))
    category = str(cfg.get("category", "RSS"))
    req = urllib.request.Request(url, headers={"User-Agent": "visualcast/0.1"})
    with urllib.request.urlopen(req, timeout=15) as resp:  # nosec B310 - scheme validated as http/https above
        xml_bytes = resp.read()
    root = _parse_safe_xml(xml_bytes)

    items: list[SourceItem] = []
    entries = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    for idx, node in enumerate(entries[:limit], start=1):
        def _text(names: list[str], current_node: Any = node) -> str:
            for name in names:
                el = current_node.find(name)
                if el is not None and el.text:
                    return el.text.strip()
            return ""

        title = _text(["title", "{http://www.w3.org/2005/Atom}title"])
        summary = _text(["description", "summary", "{http://www.w3.org/2005/Atom}summary"])
        link = _text(["link", "{http://www.w3.org/2005/Atom}link"])
        if not link:
            link_el = node.find("{http://www.w3.org/2005/Atom}link")
            if link_el is not None:
                link = str(link_el.attrib.get("href", ""))
        pub = _text(["pubDate", "updated", "{http://www.w3.org/2005/Atom}updated"])
        if not title:
            continue
        items.append(
            SourceItem(
                id=f"rss:{source_cfg['id']}:{idx:02d}",
                source_id=source_cfg["id"],
                source_type="rss_feed",
                edition_date=edition_date,
                title=title,
                summary=summary,
                category=category,
                source_label=source_cfg["id"],
                source_url=link,
                published_at=pub,
                tags=[category, "RSS"],
            )
        )
    return items


@register_adapter("json_items")
def load_json_items(source_cfg: dict[str, Any], edition_date: str) -> list[SourceItem]:
    """Load arbitrary user-maintained JSON items so any topic can plug into the framework."""
    cfg = source_cfg["config"]
    path = Path(cfg["path"]).expanduser()
    if not path.is_file():
        if source_cfg.get("optional", False) or cfg.get("optional", False):
            return []
        raise FileNotFoundError(f"JSON source file not found: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = raw["items"] if isinstance(raw, dict) and "items" in raw else raw
    source_exclusive = bool(source_cfg.get("exclusive", False))
    items: list[SourceItem] = []
    for idx, row in enumerate(rows, start=1):
        row_metrics = row.get("metrics")
        metrics = dict(row_metrics) if isinstance(row_metrics, dict) else {}
        items.append(
            SourceItem(
                id=str(row.get("id") or f"json:{source_cfg['id']}:{idx:02d}"),
                source_id=source_cfg["id"],
                source_type="json_items",
                edition_date=str(row.get("editionDate") or edition_date),
                title=str(row.get("title", "")).strip(),
                summary=str(row.get("summary", "")).strip(),
                category=str(row.get("category", "自定义")).strip(),
                why_it_matters=str(row.get("whyItMatters", "")).strip(),
                details=str(row.get("details", "")).strip(),
                source_label=str(row.get("sourceLabel") or source_cfg["id"]),
                source_url=str(row.get("sourceUrl", "")).strip(),
                published_at=str(row.get("publishedAt", edition_date)),
                tags=list(row.get("tags") or []),
                metrics=metrics,
                exclusive=bool(row.get("exclusive", source_exclusive)),
            )
        )
    return items


def collect_sources(profile: dict[str, Any], edition_date: str) -> list[SourceItem]:
    """Collect normalized items from all enabled sources configured in the profile."""
    collected: list[SourceItem] = []
    for source_cfg in profile.get("sources", []):
        if not source_cfg.get("enabled", True):
            continue
        source_type = source_cfg["type"]
        adapter = ADAPTER_REGISTRY.get(source_type)
        if adapter is None:
            raise ValueError(f"Unknown source adapter type: {source_type}. Available: {sorted(ADAPTER_REGISTRY)}")
        loaded = adapter(source_cfg, edition_date)
        weight = float(source_cfg.get("weight", 1.0))
        source_exclusive = bool(source_cfg.get("exclusive", False))
        for item in loaded:
            item.metrics["sourceWeight"] = weight
            if source_exclusive and not item.exclusive:
                item.exclusive = True
        collected.extend(loaded)
    return collected
