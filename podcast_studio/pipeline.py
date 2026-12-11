"""Episode production pipeline: ingest -> select -> validate script -> synthesize -> normalize -> build site."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from podcast_studio.audio import (
    concat_episode_audio,
    generate_stinger,
    measure_loudness,
    normalize_speech,
    sha256_file,
)
from podcast_studio.profile import load_profile
from podcast_studio.selector import select_candidates
from podcast_studio.site import build_episode_page, build_root_redirect_and_rss
from podcast_studio.sources import collect_sources
from podcast_studio.storyboard import resolve_storyboard_beats, validate_storyboard
from podcast_studio.tts import synthesize_segment


def run_ingest(profile_path: Path, edition_date: str, out_dir: Path) -> Path:
    """Step 1: Collect from configured sources and produce ranked editorial brief JSON."""
    profile = load_profile(profile_path)
    items = collect_sources(profile, edition_date)
    selected, rejected = select_candidates(items, profile)

    out_dir.mkdir(parents=True, exist_ok=True)
    brief = {
        "schemaVersion": 1,
        "profileId": profile["profileId"],
        "date": edition_date,
        "generatedAt": datetime.now(UTC).isoformat(),
        "show": profile["show"],
        "editorial": profile["editorial"],
        "candidateCount": len(items),
        "selectedCount": len(selected),
        "selected": [it.to_dict() for it in selected],
        "rejected": [
            {
                "id": it.id,
                "title": it.title,
                "score": it.score,
                "reasons": it.score_reasons,
            }
            for it in rejected
        ],
    }
    brief_path = out_dir / "brief.json"
    brief_path.write_text(json.dumps(brief, ensure_ascii=False, indent=2), encoding="utf-8")
    return brief_path


def validate_episode_durations(
    segments_meta: list[dict[str, Any]],
    total_duration_sec: float,
    editorial_cfg: dict[str, Any],
) -> list[str]:
    """Enforce editorial duration constraints: topic 30s-180s, total <= 1200s (20 min)."""
    errors: list[str] = []
    min_item = float(editorial_cfg.get("minItemDurationSec", 30))
    max_item = float(editorial_cfg.get("maxItemDurationSec", 180))
    max_total = float(editorial_cfg.get("maxTotalDurationSec", 1200))

    for seg in segments_meta:
        if seg.get("kind") == "topic":
            dur = float(seg["durationSec"])
            if dur < min_item:
                errors.append(f"Topic '{seg['id']}' duration {dur:.1f}s < min {min_item:.0f}s")
            if dur > max_item:
                errors.append(f"Topic '{seg['id']}' duration {dur:.1f}s > max {max_item:.0f}s")

    if total_duration_sec > max_total:
        errors.append(f"Total duration {total_duration_sec:.1f}s exceeds max {max_total:.0f}s (20 min)")

    return errors


def build_episode(
    profile_path: Path,
    script_path: Path,
    site_root: Path,
    work_root: Path,
    brief_path: Path | None = None,
) -> dict[str, Any]:
    """Step 2-4: Synthesize audio, normalize loudness, validate durations, build static player & RSS."""
    profile = load_profile(profile_path)
    script = json.loads(script_path.read_text(encoding="utf-8"))
    edition_date = str(script["date"])
    slug = edition_date.replace("-", "")

    voice_cfg = profile["voice"]
    editorial_cfg = profile["editorial"]
    target_lufs = float(voice_cfg.get("targetLufs", -16.0))
    true_peak = float(voice_cfg.get("truePeakDb", -1.5))
    lra = float(voice_cfg.get("lra", 11.0))

    ep_work = work_root / slug
    raw_dir = ep_work / "raw"
    norm_dir = ep_work / "norm"
    stinger_dir = ep_work / "stingers"
    ep_site_dir = site_root / slug
    media_dir = ep_site_dir / "media"
    for d in (raw_dir, norm_dir, stinger_dir, media_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Copy episode visual assets (charts, diagrams, screenshots) if present beside script.json
    src_assets_dir = script_path.parent / "assets"
    if src_assets_dir.is_dir():
        shutil.copytree(src_assets_dir, ep_site_dir / "assets", dirs_exist_ok=True)

    intro_stinger = stinger_dir / "intro.mp3"
    section_stinger = stinger_dir / "section.mp3"
    outro_stinger = stinger_dir / "outro.mp3"
    generate_stinger(intro_stinger, "intro")
    generate_stinger(section_stinger, "section")
    generate_stinger(outro_stinger, "outro")

    segments_manifest: list[dict[str, Any]] = []
    concat_plan: list[tuple[Path, int, Path | None]] = []

    raw_segments = script.get("segments", [])
    if not raw_segments:
        raise ValueError(f"Script {script_path} contains no segments")

    sb_errors: list[str] = []
    for seg in raw_segments:
        sb_errors.extend(validate_storyboard(str(seg.get("id", "?")), seg.get("storyboard")))
    if sb_errors:
        raise ValueError("Storyboard validation failed:\n- " + "\n- ".join(sb_errors))

    for idx, seg in enumerate(raw_segments):
        seg_id = str(seg["id"])
        seg_kind = str(seg.get("kind", "topic"))
        seg_type = str(seg.get("type", "audio"))
        if seg_type != "audio":
            raise ValueError(f"Phase 1 audio-only build encountered non-audio segment '{seg_id}' ({seg_type})")

        raw_mp3 = raw_dir / f"{idx:02d}-{seg_id}.mp3"
        sub_json = raw_dir / f"{idx:02d}-{seg_id}.cues.json"
        norm_mp3 = norm_dir / f"{idx:02d}-{seg_id}.mp3"
        pub_mp3 = media_dir / f"{idx:02d}-{seg_id}.mp3"

        cues = synthesize_segment(
            text=str(seg["spokenText"]),
            voice_cfg=voice_cfg,
            speaker=str(seg.get("speaker", "host")),
            output_mp3=raw_mp3,
            subtitle_json=sub_json,
        )
        duration_sec = normalize_speech(
            raw_mp3,
            norm_mp3,
            target_lufs=target_lufs,
            true_peak=true_peak,
            lra=lra,
        )
        shutil.copy2(norm_mp3, pub_mp3)

        stinger_before: Path | None = None
        if idx == 0 and seg_kind == "intro":
            stinger_before = intro_stinger
        elif seg_kind == "outro":
            stinger_before = outro_stinger
        elif seg_kind == "topic" and idx > 0:
            stinger_before = section_stinger

        pause_ms = int(seg.get("pauseAfterMs", 550))
        concat_plan.append((norm_mp3, pause_ms, stinger_before))

        resolved_sb = resolve_storyboard_beats(seg.get("storyboard"), cues, duration_sec)
        segments_manifest.append(
            {
                "id": seg_id,
                "kind": seg_kind,
                "type": "audio",
                "title": seg["title"],
                "category": seg.get("category", ""),
                "speaker": seg.get("speaker", "host"),
                "src": f"./media/{pub_mp3.name}",
                "durationSec": duration_sec,
                "bytes": pub_mp3.stat().st_size,
                "sha256": sha256_file(pub_mp3),
                "spokenText": seg["spokenText"],
                "cues": cues,
                "whatItIs": seg.get("whatItIs", ""),
                "problemSolved": seg.get("problemSolved", ""),
                "keyTakeaway": seg.get("keyTakeaway", ""),
                "highlights": seg.get("highlights", []),
                "sourceUrl": seg.get("sourceUrl", ""),
                "sourceLabel": seg.get("sourceLabel", ""),
                "sourceItemId": seg.get("sourceItemId", ""),
                "exclusive": bool(seg.get("exclusive", False)),
                "metrics": seg.get("metrics") if isinstance(seg.get("metrics"), dict) else {},
                "videoCandidate": seg.get("videoCandidate"),
                "storyboard": resolved_sb,
            }
        )

    full_mp3_name = f"mxhan-podcast-{slug}.mp3"
    full_mp3_path = media_dir / full_mp3_name
    total_duration_sec, chapter_timings = concat_episode_audio(concat_plan, full_mp3_path, ep_work / "concat")

    for seg_m, timing in zip(segments_manifest, chapter_timings):
        seg_m["episodeStartSec"] = timing["startSec"]
        seg_m["episodeEndSec"] = timing["endSec"]

    validation_errors = validate_episode_durations(segments_manifest, total_duration_sec, editorial_cfg)
    if validation_errors:
        raise ValueError("Editorial duration validation failed:\n- " + "\n- ".join(validation_errors))

    loudness = measure_loudness(full_mp3_path)

    brief_info = {"candidateCount": 0, "selectedCount": len([s for s in segments_manifest if s["kind"] == "topic"])}
    if brief_path and brief_path.is_file():
        b = json.loads(brief_path.read_text(encoding="utf-8"))
        brief_info["candidateCount"] = b.get("candidateCount", 0)
        brief_info["selectedCount"] = len([s for s in segments_manifest if s["kind"] == "topic"])

    manifest = {
        "schemaVersion": 1,
        "profileId": profile["profileId"],
        "date": edition_date,
        "mode": profile["show"].get("mode", "audio-only"),
        "title": script["title"],
        "summary": script["summary"],
        "show": profile["show"],
        "generatedAt": datetime.now(UTC).isoformat(),
        "editorialReport": brief_info,
        "audioMetrics": {
            "totalDurationSec": total_duration_sec,
            "integratedLufs": loudness.get("input_i"),
            "truePeakDb": loudness.get("input_tp"),
            "lra": loudness.get("input_lra"),
        },
        "fullAudio": {
            "src": f"./media/{full_mp3_name}",
            "durationSec": total_duration_sec,
            "bytes": full_mp3_path.stat().st_size,
            "sha256": sha256_file(full_mp3_path),
        },
        "segments": segments_manifest,
    }

    manifest_path = ep_site_dir / "episode.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    build_episode_page(manifest, ep_site_dir)

    all_manifests = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(site_root.glob("*/episode.json"))
        if p.is_file()
    ]
    build_root_redirect_and_rss(all_manifests, site_root)
    return manifest


def rebuild_site_from_script(
    script_path: Path,
    site_root: Path,
) -> dict[str, Any]:
    """Fast editorial rebuild: re-apply storyboard/copy edits onto existing built audio without re-running TTS."""
    script = json.loads(script_path.read_text(encoding="utf-8"))
    edition_date = str(script["date"])
    slug = edition_date.replace("-", "")
    ep_site_dir = site_root / slug
    manifest_path = ep_site_dir / "episode.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Existing episode manifest not found: {manifest_path}; run full build first")

    sb_errors: list[str] = []
    for seg in script.get("segments", []):
        sb_errors.extend(validate_storyboard(str(seg.get("id", "?")), seg.get("storyboard")))
    if sb_errors:
        raise ValueError("Storyboard validation failed:\n- " + "\n- ".join(sb_errors))

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    src_assets_dir = script_path.parent / "assets"
    if src_assets_dir.is_dir():
        shutil.copytree(src_assets_dir, ep_site_dir / "assets", dirs_exist_ok=True)
    script_by_id = {str(s["id"]): s for s in script.get("segments", [])}
    manifest["title"] = script.get("title", manifest["title"])
    manifest["summary"] = script.get("summary", manifest["summary"])
    manifest["schemaVersion"] = max(int(manifest.get("schemaVersion", 1)), int(script.get("schemaVersion", 2)))
    manifest["mode"] = "courseware" if any(s.get("storyboard") for s in script.get("segments", [])) else manifest.get("mode", "audio-only")

    for seg_m in manifest.get("segments", []):
        src_seg = script_by_id.get(seg_m["id"])
        if not src_seg:
            continue
        for field in ("title", "category", "whatItIs", "problemSolved", "keyTakeaway", "highlights", "sourceUrl", "sourceLabel", "exclusive", "metrics"):
            if field in src_seg:
                seg_m[field] = src_seg[field]
        seg_m["storyboard"] = resolve_storyboard_beats(
            src_seg.get("storyboard"),
            seg_m.get("cues", []),
            float(seg_m.get("durationSec", 0.0)),
        )

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    build_episode_page(manifest, ep_site_dir)

    all_manifests = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(site_root.glob("*/episode.json"))
        if p.is_file()
    ]
    build_root_redirect_and_rss(all_manifests, site_root)
    return manifest
