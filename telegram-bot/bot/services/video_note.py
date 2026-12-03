from __future__ import annotations

import asyncio
import json
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

# Telegram video notes play most reliably under ~12 MB
MAX_VIDEO_NOTE_BYTES = 12 * 1024 * 1024


class VideoNoteError(Exception):
    pass


@dataclass(slots=True)
class VideoNoteResult:
    path: Path
    duration: int
    length: int
    trimmed: bool


def check_ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


async def probe_video_duration(input_path: Path) -> float | None:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(input_path),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(stdout.decode("utf-8", errors="ignore"))
        fmt_dur = data.get("format", {}).get("duration")
        if fmt_dur is not None:
            return float(fmt_dur)
        for stream in data.get("streams", []):
            if stream.get("duration") is not None:
                return float(stream["duration"])
    except (ValueError, TypeError, json.JSONDecodeError):
        return None
    return None


async def convert_to_video_note(
    input_path: Path,
    output_path: Path,
    size: int = 480,
    max_duration: int = 60,
) -> VideoNoteResult:
    if not check_ffmpeg_available():
        raise VideoNoteError("ffmpeg/ffprobe topilmadi. Iltimos, ffmpeg o'rnating.")

    src_duration = await probe_video_duration(input_path)
    trimmed = src_duration is not None and src_duration > float(max_duration)

    used_size = size
    await _run_ffmpeg_pass(
        input_path=input_path,
        output_path=output_path,
        size=used_size,
        max_duration=max_duration if trimmed else None,
        crf=26,
        maxrate="1200k",
        bufsize="2400k",
    )

    if output_path.stat().st_size > MAX_VIDEO_NOTE_BYTES:
        logger.info("Video note 12 MB dan katta chiqdi, siqish darajasi oshirilmoqda...")
        used_size = min(size, 400)
        await _run_ffmpeg_pass(
            input_path=input_path,
            output_path=output_path,
            size=used_size,
            max_duration=max_duration if trimmed else None,
            crf=30,
            maxrate="750k",
            bufsize="1500k",
        )

    out_duration = await probe_video_duration(output_path)
    final_duration = int(round(out_duration)) if out_duration else (
        max_duration if trimmed else int(round(src_duration or 1))
    )
    final_duration = max(1, min(final_duration, max_duration))

    return VideoNoteResult(
        path=output_path,
        duration=final_duration,
        length=used_size,
        trimmed=trimmed,
    )


async def _run_ffmpeg_pass(
    input_path: Path,
    output_path: Path,
    size: int,
    max_duration: int | None,
    crf: int,
    maxrate: str,
    bufsize: str,
) -> None:
    vf = f"crop='min(iw,ih)':'min(iw,ih)',scale={size}:{size}:flags=lanczos,setsar=1"
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
    ]
    if max_duration is not None:
        cmd.extend(["-t", str(max_duration)])

    cmd.extend(
        [
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-profile:v",
            "baseline",
            "-level",
            "3.0",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-crf",
            str(crf),
            "-maxrate",
            maxrate,
            "-bufsize",
            bufsize,
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0 or not output_path.is_file():
        err_msg = stderr.decode("utf-8", errors="ignore")[-400:]
        logger.error("ffmpeg xatosi: %s", err_msg)
        raise VideoNoteError("ffmpeg videoni qayta ishlay olmadi.")
