from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import aiohttp
import yt_dlp

logger = logging.getLogger(__name__)

TARGET_YT_HEIGHTS = (360, 720, 1080)
OG_IMAGE_RE = re.compile(
    r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
OG_IMAGE_REV_RE = re.compile(
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
    re.IGNORECASE,
)
OG_TITLE_RE = re.compile(
    r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)


class MediaDownloadError(Exception):
    pass


class FileTooLargeError(MediaDownloadError):
    pass


class LiveStreamUnsupportedError(MediaDownloadError):
    pass


class PrivateOrLoginRequiredError(MediaDownloadError):
    pass


@dataclass(slots=True)
class FormatOption:
    height: int
    estimated_mb: float | None
    fits_limit: bool


@dataclass(slots=True)
class YouTubeProbe:
    title: str
    duration: int | None
    formats: list[FormatOption]
    audio_estimated_mb: float | None


@dataclass(slots=True)
class DownloadedMedia:
    path: Path
    media_type: str  # "video" | "audio" | "photo"
    title: str | None = None
    duration: int | None = None
    width: int | None = None
    height: int | None = None


def format_duration(seconds: int | float | None) -> str:
    if seconds is None or seconds < 0:
        return "noma'lum"
    total = int(seconds)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


class MediaDownloader:
    def __init__(
        self,
        max_upload_bytes: int,
        cookies_file: Path | None = None,
    ) -> None:
        self.max_upload_bytes = max_upload_bytes
        self.cookies_file = cookies_file

    def _base_opts(self, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "nocheckcertificate": True,
            "socket_timeout": 30,
            "retries": 2,
            "geo_bypass": True,
            "http_headers": {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                )
            },
        }
        if self.cookies_file and self.cookies_file.is_file():
            opts["cookiefile"] = str(self.cookies_file)
        if extra:
            opts.update(extra)
        return opts

    @staticmethod
    def _estimate_format_size(fmt: dict[str, Any], duration: float | None) -> int | None:
        size = fmt.get("filesize") or fmt.get("filesize_approx")
        if size and size > 0:
            return int(size)
        tbr = fmt.get("tbr") or fmt.get("vbr") or fmt.get("abr")
        if tbr and duration and duration > 0:
            return int((float(tbr) * 1000 / 8) * float(duration))
        return None

    async def probe_youtube(self, url: str) -> YouTubeProbe:
        return await asyncio.to_thread(self._probe_youtube_sync, url)

    def _probe_youtube_sync(self, url: str) -> YouTubeProbe:
        opts = self._base_opts({"noplaylist": True, "skip_download": True})
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as exc:
            raise MediaDownloadError(str(exc)) from exc

        if not info:
            raise MediaDownloadError("Video ma'lumotlarini olish imkoni bo'lmadi.")

        if info.get("is_live") or info.get("live_status") == "is_live":
            raise LiveStreamUnsupportedError()

        title = str(info.get("title") or "YouTube Video").strip()
        duration_raw = info.get("duration")
        duration = int(duration_raw) if duration_raw is not None else None
        formats_list: list[dict[str, Any]] = list(info.get("formats") or [])

        # Estimate best audio stream size for merged video+audio estimation
        audio_only = [
            f for f in formats_list
            if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")
        ]
        best_audio_bytes = 0
        if audio_only:
            audio_only.sort(key=lambda f: float(f.get("abr") or f.get("tbr") or 0), reverse=True)
            est = self._estimate_format_size(audio_only[0], duration)
            if est:
                best_audio_bytes = est
        elif duration:
            best_audio_bytes = int((128 * 1000 / 8) * duration)

        options: list[FormatOption] = []
        available_heights = {
            int(f["height"])
            for f in formats_list
            if f.get("height") and f.get("vcodec") not in (None, "none")
        }

        for target_h in TARGET_YT_HEIGHTS:
            # Find best matching format <= target_h (preferring exact or closest below)
            candidates = [
                f for f in formats_list
                if f.get("height")
                and f.get("vcodec") not in (None, "none")
                and int(f["height"]) == target_h
            ]
            if not candidates:
                # If exact height doesn't exist, skip unless it's 360 and smaller exists
                if target_h == 360 and available_heights and min(available_heights) < 360:
                    lowest_h = max(h for h in available_heights if h < 360)
                    candidates = [
                        f for f in formats_list
                        if f.get("height")
                        and f.get("vcodec") not in (None, "none")
                        and int(f["height"]) == lowest_h
                    ]
                else:
                    continue

            # Prefer mp4/h264 when estimating size
            candidates.sort(
                key=lambda f: (
                    1 if str(f.get("ext")) == "mp4" else 0,
                    1 if "avc" in str(f.get("vcodec") or "") else 0,
                    float(f.get("tbr") or f.get("vbr") or 0),
                ),
                reverse=True,
            )
            chosen = candidates[0]
            est_bytes = self._estimate_format_size(chosen, duration)
            if est_bytes is not None and chosen.get("acodec") in (None, "none"):
                est_bytes += best_audio_bytes

            est_mb = round(est_bytes / (1024 * 1024), 1) if est_bytes else None
            fits = est_bytes is None or est_bytes <= self.max_upload_bytes
            options.append(FormatOption(height=target_h, estimated_mb=est_mb, fits_limit=fits))

        # Fallback: if no standard heights matched (e.g. non-standard Shorts resolution)
        if not options and available_heights:
            best_h = min(max(available_heights), 1080)
            options.append(FormatOption(height=best_h, estimated_mb=None, fits_limit=True))

        audio_mp3_mb = round(((192 * 1000 / 8) * duration) / (1024 * 1024), 1) if duration else None

        return YouTubeProbe(
            title=title,
            duration=duration,
            formats=options,
            audio_estimated_mb=audio_mp3_mb,
        )

    async def download_youtube_video(
        self,
        url: str,
        height: int,
        work_dir: Path,
    ) -> DownloadedMedia:
        return await asyncio.to_thread(self._download_youtube_video_sync, url, height, work_dir)

    def _download_youtube_video_sync(
        self,
        url: str,
        height: int,
        work_dir: Path,
    ) -> DownloadedMedia:
        fmt_selector = (
            f"bestvideo[height<={height}][ext=mp4][vcodec^=avc]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={height}]+bestaudio/"
            f"best[height<={height}][ext=mp4]/best[height<={height}]/best"
        )
        opts = self._base_opts(
            {
                "noplaylist": True,
                "format": fmt_selector,
                "merge_output_format": "mp4",
                "outtmpl": str(work_dir / "yt_video.%(ext)s"),
                "max_filesize": self.max_upload_bytes + 5 * 1024 * 1024,
            }
        )
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
        except Exception as exc:
            msg = str(exc).lower()
            if "larger than max-filesize" in msg:
                raise FileTooLargeError() from exc
            raise MediaDownloadError(str(exc)) from exc

        media_file = self._find_downloaded_file(work_dir, preferred_exts=(".mp4", ".mkv", ".webm"))
        if media_file is None:
            raise MediaDownloadError("Yuklangan video fayl topilmadi.")

        if media_file.stat().st_size > self.max_upload_bytes:
            raise FileTooLargeError()

        req_dl = (info.get("requested_downloads") or [{}])[0] if info else {}
        width = (info.get("width") if info else None) or req_dl.get("width")
        height_px = (info.get("height") if info else None) or req_dl.get("height")
        duration = (info.get("duration") if info else None) or req_dl.get("duration")

        return DownloadedMedia(
            path=media_file,
            media_type="video",
            title=str(info.get("title") or "").strip() or None if info else None,
            duration=int(duration) if duration else None,
            width=int(width) if width else None,
            height=int(height_px) if height_px else None,
        )

    async def download_audio_mp3(self, url: str, work_dir: Path) -> DownloadedMedia:
        return await asyncio.to_thread(self._download_audio_mp3_sync, url, work_dir)

    def _download_audio_mp3_sync(self, url: str, work_dir: Path) -> DownloadedMedia:
        opts = self._base_opts(
            {
                "noplaylist": True,
                "format": "bestaudio/best",
                "outtmpl": str(work_dir / "audio.%(ext)s"),
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
        )
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
        except Exception as exc:
            self._raise_mapped_error(exc)

        audio_file = self._find_downloaded_file(work_dir, preferred_exts=(".mp3", ".m4a", ".ogg"))
        if audio_file is None:
            raise MediaDownloadError("Audio fayl yaratilmadi.")

        if audio_file.stat().st_size > self.max_upload_bytes:
            raise FileTooLargeError()

        return DownloadedMedia(
            path=audio_file,
            media_type="audio",
            title=str(info.get("title") or "Audio").strip() if info else "Audio",
            duration=int(info["duration"]) if info and info.get("duration") else None,
        )

    async def download_social_media(
        self,
        url: str,
        platform: str,
        work_dir: Path,
    ) -> list[DownloadedMedia]:
        try:
            items = await asyncio.to_thread(self._download_social_sync, url, work_dir)
            if items:
                return items
        except PrivateOrLoginRequiredError:
            raise
        except FileTooLargeError:
            raise
        except MediaDownloadError as exc:
            if platform == "pinterest":
                logger.info("yt-dlp Pinterest video topmadi (%s), rasm pin sifatida tekshirilmoqda...", exc)
                photo = await self._download_pinterest_image_fallback(url, work_dir)
                if photo is not None:
                    return [photo]
            raise

        if platform == "pinterest":
            photo = await self._download_pinterest_image_fallback(url, work_dir)
            if photo is not None:
                return [photo]

        raise MediaDownloadError("Media fayl topilmadi.")

    def _download_social_sync(self, url: str, work_dir: Path) -> list[DownloadedMedia]:
        opts = self._base_opts(
            {
                "format": (
                    "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
                    "best[ext=mp4]/best"
                ),
                "merge_output_format": "mp4",
                "outtmpl": str(work_dir / "%(autonumber)02d_%(id)s.%(ext)s"),
                "playlistend": 10,  # Telegram MediaGroup supports up to 10 items
            }
        )
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
        except Exception as exc:
            self._raise_mapped_error(exc)

        if not info:
            raise MediaDownloadError("Media ma'lumotlari olinmadi.")

        entries = info.get("entries") if info.get("_type") == "playlist" else [info]
        entries = [e for e in (entries or []) if e]

        files = sorted(
            [p for p in work_dir.iterdir() if p.is_file() and not p.name.endswith(".part")],
            key=lambda p: p.name,
        )
        if not files:
            raise MediaDownloadError("Yuklab olingan fayllar topilmadi.")

        results: list[DownloadedMedia] = []
        for idx, file_path in enumerate(files[:10]):
            if file_path.stat().st_size > self.max_upload_bytes:
                raise FileTooLargeError()
            ext = file_path.suffix.lower()
            entry = entries[idx] if idx < len(entries) else (entries[0] if entries else {})
            if ext in {".jpg", ".jpeg", ".png", ".webp"}:
                media_type = "photo"
            else:
                media_type = "video"
            results.append(
                DownloadedMedia(
                    path=file_path,
                    media_type=media_type,
                    title=str(entry.get("title") or info.get("title") or "").strip() or None,
                    duration=int(entry["duration"]) if entry.get("duration") else None,
                    width=int(entry["width"]) if entry.get("width") else None,
                    height=int(entry["height"]) if entry.get("height") else None,
                )
            )
        return results

    async def _download_pinterest_image_fallback(
        self,
        url: str,
        work_dir: Path,
    ) -> DownloadedMedia | None:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        }
        timeout = aiohttp.ClientTimeout(total=20)
        try:
            async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
                async with session.get(url, allow_redirects=True) as resp:
                    if resp.status >= 400:
                        return None
                    html = await resp.text(errors="ignore")

                match = OG_IMAGE_RE.search(html) or OG_IMAGE_REV_RE.search(html)
                if not match:
                    return None
                img_url = match.group(1).replace("&amp;", "&")
                title_match = OG_TITLE_RE.search(html)
                title = title_match.group(1).strip() if title_match else None

                async with session.get(img_url) as img_resp:
                    if img_resp.status >= 400:
                        return None
                    data = await img_resp.read()
                    if not data or len(data) > self.max_upload_bytes:
                        return None

                ext = ".jpg"
                content_type = (img_resp.headers.get("Content-Type") or "").lower()
                if "png" in content_type:
                    ext = ".png"
                elif "webp" in content_type:
                    ext = ".webp"

                out_path = work_dir / f"pinterest_image{ext}"
                out_path.write_bytes(data)
                return DownloadedMedia(path=out_path, media_type="photo", title=title)
        except Exception as exc:
            logger.debug("Pinterest rasm fallback xatosi: %s", exc)
            return None

    @staticmethod
    def _find_downloaded_file(work_dir: Path, preferred_exts: tuple[str, ...]) -> Path | None:
        files = [p for p in work_dir.iterdir() if p.is_file() and not p.name.endswith(".part")]
        if not files:
            return None
        for ext in preferred_exts:
            for f in files:
                if f.suffix.lower() == ext:
                    return f
        return max(files, key=lambda p: p.stat().st_size)

    @staticmethod
    def _raise_mapped_error(exc: Exception) -> None:
        msg = str(exc).lower()
        if any(
            token in msg
            for token in (
                "login required",
                "private",
                "only available for registered users",
                "requires authentication",
                "stories",
                "requested content is not available",
            )
        ):
            raise PrivateOrLoginRequiredError(str(exc)) from exc
        if "larger than max-filesize" in msg:
            raise FileTooLargeError() from exc
        raise MediaDownloadError(str(exc)) from exc
