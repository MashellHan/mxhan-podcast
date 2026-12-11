"""Audio post-processing: loudness normalization, gentle stinger chimes, concat & probing."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


def probe_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return round(float(out), 3)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_speech(
    input_mp3: Path,
    output_mp3: Path,
    target_lufs: float = -16.0,
    true_peak: float = -1.5,
    lra: float = 11.0,
) -> float:
    """Normalize speech loudness (EBU R128), remove sub-75Hz rumble, encode clean 128k 44.1kHz stereo MP3."""
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    af = (
        f"highpass=f=75,"
        f"loudnorm=I={target_lufs}:TP={true_peak}:LRA={lra},"
        f"aresample=44100"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_mp3),
            "-af",
            af,
            "-ac",
            "2",
            "-ar",
            "44100",
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(output_mp3),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return probe_duration(output_mp3)


def generate_stinger(output_mp3: Path, kind: str = "section") -> float:
    """Synthesize a clean, subtle broadcast chime using ffmpeg (no external asset dependencies)."""
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    if kind == "intro":
        # Warm 2-note ascending fifth chime (~1.1s)
        expr = (
            "0.18*sin(2*PI*440*t)*exp(-4.0*t)"
            "+0.14*sin(2*PI*659.25*max(t-0.18,0))*gt(t,0.18)*exp(-3.6*max(t-0.18,0))"
            "+0.10*sin(2*PI*880*max(t-0.36,0))*gt(t,0.36)*exp(-4.2*max(t-0.36,0))"
        )
        dur = 1.15
    elif kind == "outro":
        expr = (
            "0.16*sin(2*PI*659.25*t)*exp(-3.8*t)"
            "+0.14*sin(2*PI*440*max(t-0.22,0))*gt(t,0.22)*exp(-3.2*max(t-0.22,0))"
        )
        dur = 1.1
    else:
        # Subtle 0.42s transition chime between topics
        expr = (
            "0.12*sin(2*PI*587.33*t)*exp(-7.5*t)"
            "+0.09*sin(2*PI*880*max(t-0.10,0))*gt(t,0.10)*exp(-7.5*max(t-0.10,0))"
        )
        dur = 0.48

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"aevalsrc='{expr}':s=44100:d={dur}",
            "-af",
            "afade=t=in:st=0:d=0.02,afade=t=out:st=0.35:d=0.12,aformat=channel_layouts=stereo",
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(output_mp3),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return probe_duration(output_mp3)


def generate_silence(output_mp3: Path, duration_ms: int) -> None:
    dur = max(0.05, duration_ms / 1000.0)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r=44100:cl=stereo",
            "-t",
            f"{dur:.3f}",
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(output_mp3),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def concat_episode_audio(segment_files: list[tuple[Path, int, Path | None]], output_mp3: Path, work_dir: Path) -> tuple[float, list[dict[str, Any]]]:
    """Concatenate normalized audio segments with pauses and optional stingers into one full MP3.

    Returns (total_duration_sec, chapter_timings).
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    concat_inputs: list[Path] = []
    timings: list[dict[str, Any]] = []
    cursor = 0.0

    for idx, (seg_mp3, pause_ms, stinger_before) in enumerate(segment_files):
        if stinger_before is not None and stinger_before.is_file():
            concat_inputs.append(stinger_before)
            cursor += probe_duration(stinger_before)

        start_sec = round(cursor, 3)
        dur_sec = probe_duration(seg_mp3)
        end_sec = round(start_sec + dur_sec, 3)
        timings.append({"index": idx, "startSec": start_sec, "endSec": end_sec, "durationSec": dur_sec})
        concat_inputs.append(seg_mp3)
        cursor = end_sec

        if pause_ms > 0 and idx < len(segment_files) - 1:
            sil = work_dir / f"silence-{idx:02d}-{pause_ms}ms.mp3"
            generate_silence(sil, pause_ms)
            concat_inputs.append(sil)
            cursor += probe_duration(sil)

    list_file = work_dir / "concat.txt"
    lines = [f"file '{p.resolve().as_posix()}'" for p in concat_inputs]
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    # Use filter_complex concat to avoid libmp3lame AVFrame padding errors across heterogeneous MP3 frames
    cmd: list[str] = ["ffmpeg", "-y"]
    for p in concat_inputs:
        cmd.extend(["-i", str(p.resolve())])
    n = len(concat_inputs)
    filter_expr = "".join(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}];" for i in range(n))
    filter_expr += "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[outa]"
    cmd.extend([
        "-filter_complex", filter_expr,
        "-map", "[outa]",
        "-codec:a", "libmp3lame",
        "-b:a", "128k",
        "-ar", "44100",
        "-ac", "2",
        str(output_mp3),
    ])
    subprocess.run(
        cmd,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return probe_duration(output_mp3), timings


def measure_loudness(audio_path: Path) -> dict[str, Any]:
    """Measure integrated LUFS and true peak via ffmpeg loudnorm analysis pass."""
    proc = subprocess.run(
        [
            "ffmpeg",
            "-i",
            str(audio_path),
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    stderr = proc.stderr
    start = stderr.rfind("{")
    end = stderr.rfind("}")
    if start == -1 or end == -1:
        return {}
    return json.loads(stderr[start : end + 1])
