"""Command-line interface for visual-pod."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from podcast_studio.pipeline import build_episode, rebuild_site_from_script, run_ingest


def main() -> None:
    parser = argparse.ArgumentParser(description="visual-pod: configurable audio-synced courseware podcast pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Collect and rank candidate items from profile sources")
    p_ingest.add_argument("--profile", required=True, help="Path to profile JSON")
    p_ingest.add_argument("--date", required=True, help="Edition date YYYY-MM-DD")
    p_ingest.add_argument("--out", required=True, help="Output directory for brief.json")

    p_build = sub.add_parser("build", help="Synthesize audio, validate durations, and build podcast site")
    p_build.add_argument("--profile", required=True, help="Path to profile JSON")
    p_build.add_argument("--script", required=True, help="Path to episode script JSON")
    p_build.add_argument("--brief", help="Optional brief.json path for candidate counts")
    p_build.add_argument("--site-out", default="./output/site", help="Static site output root")
    p_build.add_argument("--work-dir", default="./output/work", help="Working directory for intermediate audio")

    p_site = sub.add_parser("render-site", help="Re-render interactive courseware webpage from script.json using existing audio")
    p_site.add_argument("--script", required=True, help="Path to episode script JSON")
    p_site.add_argument("--site-out", default="./output/site", help="Static site output root")

    args = parser.parse_args()
    if args.command == "ingest":
        brief_path = run_ingest(Path(args.profile), args.date, Path(args.out))
        brief = json.loads(brief_path.read_text(encoding="utf-8"))
        print(
            f"[ingest] profile={brief['profileId']} date={brief['date']} "
            f"candidates={brief['candidateCount']} selected={brief['selectedCount']} -> {brief_path}"
        )
    elif args.command == "build":
        manifest = build_episode(
            profile_path=Path(args.profile),
            script_path=Path(args.script),
            site_root=Path(args.site_out),
            work_root=Path(args.work_dir),
            brief_path=Path(args.brief) if args.brief else None,
        )
        print(
            f"[build] date={manifest['date']} segments={len(manifest['segments'])} "
            f"total={manifest['audioMetrics']['totalDurationSec']}s "
            f"lufs={manifest['audioMetrics']['integratedLufs']} "
            f"mp3={manifest['fullAudio']['src']}"
        )
    elif args.command == "render-site":
        manifest = rebuild_site_from_script(
            script_path=Path(args.script),
            site_root=Path(args.site_out),
        )
        sb_count = sum(1 for s in manifest["segments"] if s.get("storyboard"))
        print(
            f"[render-site] date={manifest['date']} mode={manifest['mode']} "
            f"segments={len(manifest['segments'])} storyboards={sb_count}"
        )


if __name__ == "__main__":
    main()
