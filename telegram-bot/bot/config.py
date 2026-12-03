from __future__ import annotations

import base64
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    return int(value.strip())


def _parse_admin_ids(value: str | None) -> set[int]:
    if not value:
        return set()
    ids: set[int] = set()
    for part in value.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids


@dataclass(slots=True)
class Config:
    bot_token: str
    admin_ids: set[int]
    db_path: Path
    temp_dir: Path
    max_concurrent_jobs: int
    user_cooldown_seconds: float
    max_upload_bytes: int
    max_download_bytes: int
    video_note_size: int
    video_note_max_duration: int
    show_signature: bool
    signature_template: str | None
    cookies_file: Path | None
    gemini_api_key: str | None
    gemini_model: str
    gemini_tts_model: str
    gemini_tts_voice: str
    log_level: str

    @classmethod
    def from_env(cls) -> Config:
        load_dotenv()

        bot_token = os.getenv("BOT_TOKEN", "").strip()
        if not bot_token:
            raise ValueError(
                "BOT_TOKEN topilmadi! .env fayliga yoki Railway Variables bo'limiga BOT_TOKEN kiriting."
            )

        admin_ids = _parse_admin_ids(os.getenv("ADMIN_ID") or os.getenv("ADMIN_IDS"))
        db_path = Path(os.getenv("DB_PATH", "data/bot.db"))
        temp_dir = Path(os.getenv("TEMP_DIR", tempfile.gettempdir())) / "tg_media_bot"

        cookies_file = _resolve_cookies_file(
            cookies_path_env=os.getenv("COOKIES_FILE"),
            cookies_content_env=os.getenv("COOKIES_CONTENT"),
            cookies_b64_env=os.getenv("COOKIES_BASE64"),
            temp_dir=temp_dir,
        )

        return cls(
            bot_token=bot_token,
            admin_ids=admin_ids,
            db_path=db_path,
            temp_dir=temp_dir,
            max_concurrent_jobs=_parse_int(os.getenv("MAX_CONCURRENT_JOBS"), 3),
            user_cooldown_seconds=float(os.getenv("USER_COOLDOWN_SECONDS", "3")),
            max_upload_bytes=_parse_int(os.getenv("MAX_UPLOAD_MB"), 49) * 1024 * 1024,
            max_download_bytes=_parse_int(os.getenv("MAX_DOWNLOAD_MB"), 20) * 1024 * 1024,
            video_note_size=_parse_int(os.getenv("VIDEO_NOTE_SIZE"), 480),
            video_note_max_duration=_parse_int(os.getenv("VIDEO_NOTE_MAX_DURATION"), 60),
            show_signature=_parse_bool(os.getenv("SHOW_SIGNATURE"), default=True),
            signature_template=os.getenv("BOT_SIGNATURE_TEXT") or None,
            cookies_file=cookies_file,
            gemini_api_key=(os.getenv("GEMINI_API_KEY") or "").strip() or None,
            gemini_model=(os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite").strip(),
            gemini_tts_model=(os.getenv("GEMINI_TTS_MODEL") or "gemini-3.8-flash-tts").strip(),
            gemini_tts_voice=(os.getenv("GEMINI_TTS_VOICE") or "Kore").strip(),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )


def _resolve_cookies_file(
    cookies_path_env: str | None,
    cookies_content_env: str | None,
    cookies_b64_env: str | None,
    temp_dir: Path,
) -> Path | None:
    if cookies_path_env:
        path = Path(cookies_path_env.strip())
        if path.is_file():
            return path

    raw_content: str | None = None
    if cookies_b64_env and cookies_b64_env.strip():
        raw_content = base64.b64decode(cookies_b64_env.strip()).decode("utf-8")
    elif cookies_content_env and cookies_content_env.strip():
        raw_content = cookies_content_env

    if raw_content:
        temp_dir.mkdir(parents=True, exist_ok=True)
        out_path = temp_dir / "runtime_cookies.txt"
        out_path.write_text(raw_content, encoding="utf-8")
        try:
            os.chmod(out_path, 0o600)
        except OSError:
            pass
        return out_path

    return None
