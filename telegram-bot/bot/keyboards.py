from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot import texts
from bot.services.downloader import FormatOption


def youtube_formats_keyboard(
    url_id: str,
    options: list[FormatOption],
    audio_mb: float | None,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    video_row: list[InlineKeyboardButton] = []

    for opt in options:
        if not opt.fits_limit:
            continue
        size_label = f" (~{opt.estimated_mb} MB)" if opt.estimated_mb is not None else ""
        video_row.append(
            InlineKeyboardButton(
                text=f"🎬 {opt.height}p{size_label}",
                callback_data=f"yt:{opt.height}:{url_id}",
            )
        )
        if len(video_row) == 2:
            rows.append(video_row)
            video_row = []

    if video_row:
        rows.append(video_row)

    audio_size = f" (~{audio_mb} MB)" if audio_mb is not None else ""
    rows.append(
        [
            InlineKeyboardButton(
                text=f"{texts.BTN_AUDIO}{audio_size}",
                callback_data=f"aud:{url_id}",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def post_video_actions_keyboard(
    url_id: str | None = None,
    include_audio: bool = True,
    include_round: bool = True,
) -> InlineKeyboardMarkup | None:
    row: list[InlineKeyboardButton] = []
    if include_audio and url_id:
        row.append(
            InlineKeyboardButton(
                text=texts.BTN_AUDIO,
                callback_data=f"aud:{url_id}",
            )
        )
    if include_round:
        row.append(
            InlineKeyboardButton(
                text=texts.BTN_ROUND,
                callback_data="rnd:msg",
            )
        )
    if not row:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[row])
