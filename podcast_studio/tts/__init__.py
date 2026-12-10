"""Pluggable TTS synthesis layer (Edge TTS default, macOS say fallback, extensible registry)."""

from __future__ import annotations

import asyncio
import re
import subprocess
from pathlib import Path
from typing import Any


def apply_pronunciation_map(text: str, pronunciation_map: dict[str, str]) -> str:
    """Normalize acronyms and brand terms so Chinese TTS pronounces them cleanly."""
    if not pronunciation_map:
        return text
    result = text
    for term in sorted(pronunciation_map.keys(), key=len, reverse=True):
        replacement = pronunciation_map[term]
        if re.fullmatch(r"[A-Za-z0-9._-]+", term):
            pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])")
            result = pattern.sub(replacement, result)
        else:
            result = result.replace(term, replacement)
    return result


async def _synth_edge_tts_async(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    output_mp3: Path,
    subtitle_json: Path | None = None,
) -> list[dict[str, Any]]:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch, boundary="SentenceBoundary")
    cues: list[dict[str, Any]] = []
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    with output_mp3.open("wb") as audio_fp:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                audio_fp.write(chunk["data"])
            elif chunk["type"] in ("SentenceBoundary", "WordBoundary"):
                cues.append(
                    {
                        "startSec": round(chunk["offset"] / 10_000_000, 3),
                        "endSec": round((chunk["offset"] + chunk["duration"]) / 10_000_000, 3),
                        "text": chunk["text"],
                    }
                )
    if subtitle_json is not None:
        import json

        subtitle_json.write_text(json.dumps(cues, ensure_ascii=False, indent=2), encoding="utf-8")
    return cues


def synthesize_segment(
    text: str,
    voice_cfg: dict[str, Any],
    speaker: str,
    output_mp3: Path,
    subtitle_json: Path | None = None,
) -> list[dict[str, Any]]:
    """Synthesize one segment using the configured TTS provider."""
    provider = voice_cfg.get("provider", "edge-tts")
    speakers = voice_cfg.get("speakers", {})
    sp = speakers.get(speaker, {})
    voice_name = sp.get("voice") or voice_cfg.get("defaultVoice", "zh-CN-YunyangNeural")
    rate = sp.get("rate") or voice_cfg.get("rate", "+4%")
    pitch = sp.get("pitch") or voice_cfg.get("pitch", "+0Hz")
    spoken = apply_pronunciation_map(text, voice_cfg.get("pronunciationMap", {}))

    if provider == "edge-tts":
        return asyncio.run(_synth_edge_tts_async(spoken, voice_name, rate, pitch, output_mp3, subtitle_json))

    if provider == "macos-say":
        tmp_aiff = output_mp3.with_suffix(".aiff")
        say_voice = sp.get("voice") or "Tingting"
        subprocess.run(["say", "-v", say_voice, "-o", str(tmp_aiff), spoken], check=True)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tmp_aiff), "-codec:a", "libmp3lame", "-b:a", "128k", str(output_mp3)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        tmp_aiff.unlink(missing_ok=True)
        return []

    raise ValueError(f"Unsupported TTS provider: {provider}")
