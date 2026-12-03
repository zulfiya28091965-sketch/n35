from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction, ChatType
from aiogram.types import FSInputFile, Message

from bot import texts
from bot.context import AppContext
from bot.limiter import UserBusyError, UserCooldownError
from bot.services.video_note import VideoNoteError, convert_to_video_note

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v")

router = Router(name="video_note")
router.message.filter(F.chat.type == ChatType.PRIVATE)


def _is_video_document(message: Message) -> bool:
    doc = message.document
    if not doc:
        return False
    if doc.mime_type and doc.mime_type.lower().startswith("video/"):
        return True
    if doc.file_name and doc.file_name.lower().endswith(VIDEO_EXTENSIONS):
        return True
    return False


async def convert_telegram_file_to_video_note(
    bot: Bot,
    chat_id: int,
    user_id: int,
    file_id: str,
    file_size: int | None,
    ctx: AppContext,
    reply_to_message_id: int | None = None,
) -> None:
    if file_size is not None and file_size > ctx.config.max_download_bytes:
        await bot.send_message(
            chat_id=chat_id,
            text=texts.FILE_TOO_LARGE_DOWNLOAD_TEXT,
            reply_to_message_id=reply_to_message_id,
        )
        return

    status_msg: Message | None = None
    try:
        async with ctx.limiter.acquire(user_id):
            status_msg = await bot.send_message(
                chat_id=chat_id,
                text=texts.CONVERTING_ROUND_TEXT,
                reply_to_message_id=reply_to_message_id,
            )
            ctx.config.temp_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=ctx.config.temp_dir, prefix="round_") as tmp:
                tmp_dir = Path(tmp)
                input_path = tmp_dir / "input_video.mp4"
                output_path = tmp_dir / "video_note.mp4"

                tg_file = await bot.get_file(file_id)
                if tg_file.file_size and tg_file.file_size > ctx.config.max_download_bytes:
                    await _safe_edit_or_send(bot, chat_id, status_msg, texts.FILE_TOO_LARGE_DOWNLOAD_TEXT)
                    return
                if not tg_file.file_path:
                    raise VideoNoteError("Telegram fayl yo'lini qaytarmadi.")

                await bot.download_file(tg_file.file_path, destination=input_path)

                result = await convert_to_video_note(
                    input_path=input_path,
                    output_path=output_path,
                    size=ctx.config.video_note_size,
                    max_duration=ctx.config.video_note_max_duration,
                )

                await bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_VIDEO_NOTE)
                await bot.send_video_note(
                    chat_id=chat_id,
                    video_note=FSInputFile(result.path),
                    duration=result.duration,
                    length=result.length,
                    reply_to_message_id=reply_to_message_id,
                )

                await ctx.db.record_job(user_id=user_id, category="round", media_type="video_note")

                if result.trimmed:
                    await _safe_edit_or_send(bot, chat_id, status_msg, texts.ROUND_TRIMMED_NOTICE)
                else:
                    await _safe_delete(status_msg)

    except UserBusyError:
        await bot.send_message(chat_id=chat_id, text=texts.BUSY_USER_TEXT)
    except UserCooldownError:
        await bot.send_message(chat_id=chat_id, text=texts.COOLDOWN_TEXT)
    except VideoNoteError as exc:
        logger.warning("VideoNote xatosi (user=%s): %s", user_id, exc)
        await _safe_edit_or_send(bot, chat_id, status_msg, texts.ROUND_ERROR_TEXT)
    except Exception as exc:
        logger.exception("Dumaloq videoga o'tkazishda kutilmagan xato (user=%s): %s", user_id, exc)
        if "file is too big" in str(exc).lower():
            await _safe_edit_or_send(bot, chat_id, status_msg, texts.FILE_TOO_LARGE_DOWNLOAD_TEXT)
        else:
            await _safe_edit_or_send(bot, chat_id, status_msg, texts.ROUND_ERROR_TEXT)


@router.message(F.video_note)
async def handle_already_video_note(message: Message, ctx: AppContext) -> None:
    if message.from_user:
        await ctx.db.touch_user(
            user_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
        )
    await message.reply(texts.ALREADY_ROUND_TEXT)


@router.message(F.video)
async def handle_direct_video(message: Message, bot: Bot, ctx: AppContext) -> None:
    if not message.from_user or not message.video:
        return

    await ctx.db.touch_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    await convert_telegram_file_to_video_note(
        bot=bot,
        chat_id=message.chat.id,
        user_id=message.from_user.id,
        file_id=message.video.file_id,
        file_size=message.video.file_size,
        ctx=ctx,
        reply_to_message_id=message.message_id,
    )


@router.message(F.document.func(lambda d: d is not None))
async def handle_video_document(message: Message, bot: Bot, ctx: AppContext) -> None:
    if not message.from_user or not _is_video_document(message) or not message.document:
        return

    await ctx.db.touch_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    await convert_telegram_file_to_video_note(
        bot=bot,
        chat_id=message.chat.id,
        user_id=message.from_user.id,
        file_id=message.document.file_id,
        file_size=message.document.file_size,
        ctx=ctx,
        reply_to_message_id=message.message_id,
    )


async def _safe_delete(msg: Message | None) -> None:
    if msg is None:
        return
    try:
        await msg.delete()
    except Exception:
        pass


async def _safe_edit_or_send(bot: Bot, chat_id: int, msg: Message | None, text: str) -> None:
    if msg is not None:
        try:
            await msg.edit_text(text)
            return
        except Exception:
            pass
    await bot.send_message(chat_id=chat_id, text=text)
