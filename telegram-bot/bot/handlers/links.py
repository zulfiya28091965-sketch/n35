from __future__ import annotations

import html
import logging
import tempfile
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction, ChatType
from aiogram.types import CallbackQuery, FSInputFile, InputMediaPhoto, InputMediaVideo, Message

from bot import texts
from bot.context import AppContext
from bot.handlers.video_note import convert_telegram_file_to_video_note
from bot.keyboards import post_video_actions_keyboard, youtube_formats_keyboard
from bot.limiter import UserBusyError, UserCooldownError
from bot.services.downloader import (
    FileTooLargeError,
    LiveStreamUnsupportedError,
    MediaDownloadError,
    PrivateOrLoginRequiredError,
    format_duration,
)
from bot.services.url_parser import (
    UnsupportedPlaylistError,
    UnsupportedStoriesError,
    UnsupportedUrlError,
    extract_first_url,
    parse_supported_url,
)

logger = logging.getLogger(__name__)

router = Router(name="links")
router.message.filter(F.chat.type == ChatType.PRIVATE)
router.callback_query.filter(F.message.chat.type == ChatType.PRIVATE)


@router.message(F.text & ~F.text.startswith("/"))
async def handle_text_message(message: Message, bot: Bot, ctx: AppContext) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id
    await ctx.db.touch_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )

    raw_url = extract_first_url(message.text)
    if not raw_url:
        if ctx.ai_advisor is not None:
            await _handle_ai_question(message, bot, ctx)
            return
        await message.answer(texts.NOT_A_VIDEO_OR_LINK_TEXT)
        return

    try:
        parsed = parse_supported_url(raw_url)
    except UnsupportedPlaylistError:
        await message.reply(texts.UNSUPPORTED_PLAYLIST_TEXT)
        return
    except UnsupportedStoriesError:
        await message.reply(texts.INSTAGRAM_PRIVATE_OR_STORIES_TEXT)
        return
    except UnsupportedUrlError:
        await message.reply(texts.UNSUPPORTED_LINK_TEXT)
        return

    url_id = await ctx.db.save_url(parsed.url, parsed.platform)

    if parsed.platform == "youtube":
        await _handle_youtube_link(message, parsed.url, url_id, ctx)
    else:
        await _handle_social_link(message, bot, parsed.url, parsed.platform, url_id, ctx)


async def _send_ai_reply(
    message: Message,
    bot: Bot,
    ctx: AppContext,
    html_reply: str,
    plain_reply: str,
    force_voice: bool = False,
) -> None:
    if not message.from_user or ctx.ai_advisor is None:
        return

    user_id = message.from_user.id
    want_voice = force_voice or ctx.ai_advisor.is_voice_enabled(user_id)

    if want_voice:
        try:
            await bot.send_chat_action(message.chat.id, ChatAction.RECORD_VOICE)
            ctx.config.temp_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=ctx.config.temp_dir, prefix="tts_") as tmp:
                ogg_path = Path(tmp) / "reply.ogg"
                await ctx.ai_advisor.synthesize_speech(plain_reply, ogg_path)
                await bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_VOICE)
                await message.reply_voice(voice=FSInputFile(ogg_path))
        except Exception as tts_exc:
            logger.warning("Gemini TTS voice error (user=%s): %s", user_id, tts_exc)

    for i in range(0, len(html_reply), 4000):
        await message.answer(html_reply[i : i + 4000], disable_web_page_preview=True)


async def _handle_ai_question(message: Message, bot: Bot, ctx: AppContext) -> None:
    if not message.from_user or not message.text or ctx.ai_advisor is None:
        return

    user_id = message.from_user.id
    try:
        await bot.send_chat_action(message.chat.id, ChatAction.TYPING)
        html_reply, plain_reply = await ctx.ai_advisor.ask(user_id=user_id, user_message=message.text)
        if not html_reply:
            await message.answer(texts.AI_ERROR_TEXT)
            return
        await _send_ai_reply(message, bot, ctx, html_reply, plain_reply)
        await ctx.db.record_job(user_id=user_id, category="ai", media_type="voice" if ctx.ai_advisor.is_voice_enabled(user_id) else "text")
    except Exception as exc:
        logger.warning("AI advisor error (user=%s): %s", user_id, exc)
        await message.answer(texts.AI_ERROR_TEXT)


@router.message(F.voice)
async def handle_voice_message(message: Message, bot: Bot, ctx: AppContext) -> None:
    if not message.from_user or not message.voice or ctx.ai_advisor is None:
        return

    user_id = message.from_user.id
    await ctx.db.touch_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )

    try:
        await bot.send_chat_action(message.chat.id, ChatAction.RECORD_VOICE)
        ctx.config.temp_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ctx.config.temp_dir, prefix="in_voice_") as tmp:
            in_path = Path(tmp) / "input.ogg"
            tg_file = await bot.get_file(message.voice.file_id)
            if not tg_file.file_path:
                await message.answer(texts.AI_ERROR_TEXT)
                return
            await bot.download_file(tg_file.file_path, destination=in_path)
            audio_bytes = in_path.read_bytes()

        mime_type = message.voice.mime_type or "audio/ogg"
        html_reply, plain_reply = await ctx.ai_advisor.ask_voice(
            user_id=user_id,
            audio_bytes=audio_bytes,
            mime_type=mime_type,
        )
        if not html_reply:
            await message.answer(texts.AI_ERROR_TEXT)
            return
        await _send_ai_reply(message, bot, ctx, html_reply, plain_reply, force_voice=True)
        await ctx.db.record_job(user_id=user_id, category="ai", media_type="voice")
    except Exception as exc:
        logger.warning("AI voice handler error (user=%s): %s", user_id, exc)
        await message.answer(texts.AI_ERROR_TEXT)


async def _handle_youtube_link(
    message: Message,
    url: str,
    url_id: str,
    ctx: AppContext,
) -> None:
    user_id = message.from_user.id  # type: ignore[union-attr]
    status_msg: Message | None = None
    try:
        async with ctx.limiter.acquire(user_id):
            status_msg = await message.reply(texts.PROBING_LINK_TEXT)
            probe = await ctx.downloader.probe_youtube(url)

            kb = youtube_formats_keyboard(url_id, probe.formats, probe.audio_estimated_mb)
            has_video_under_limit = any(opt.fits_limit for opt in probe.formats)

            header = texts.YT_CHOOSE_FORMAT_TEXT.format(
                title=html.escape(probe.title),
                duration=format_duration(probe.duration),
            )
            if not has_video_under_limit:
                header = f"{header}\n\n{texts.YT_NO_FORMATS_UNDER_LIMIT_TEXT}"

            await status_msg.edit_text(header, reply_markup=kb)

    except UserBusyError:
        await message.reply(texts.BUSY_USER_TEXT)
    except UserCooldownError:
        await message.reply(texts.COOLDOWN_TEXT)
    except LiveStreamUnsupportedError:
        await _edit_or_reply(message, status_msg, texts.UNSUPPORTED_LIVE_TEXT)
    except MediaDownloadError as exc:
        logger.warning("YouTube probe xatosi (url=%s): %s", url, exc)
        await _edit_or_reply(message, status_msg, texts.GENERIC_ERROR_TEXT)
    except Exception as exc:
        logger.exception("YouTube probe kutilmagan xato: %s", exc)
        await _edit_or_reply(message, status_msg, texts.GENERIC_ERROR_TEXT)


async def _handle_social_link(
    message: Message,
    bot: Bot,
    url: str,
    platform: str,
    url_id: str,
    ctx: AppContext,
) -> None:
    user_id = message.from_user.id  # type: ignore[union-attr]

    # Check Telegram file_id cache first
    cached = await ctx.db.get_cached_media(url_id, "default")
    if cached:
        media_type, file_id, cached_title = cached
        caption = ctx.build_caption(cached_title)
        try:
            if media_type == "video":
                await message.reply_video(
                    video=file_id,
                    caption=caption,
                    reply_markup=post_video_actions_keyboard(
                        url_id=url_id, include_audio=True, include_round=True
                    ),
                    supports_streaming=True,
                )
            elif media_type == "photo":
                await message.reply_photo(photo=file_id, caption=caption)
            await ctx.db.record_job(user_id=user_id, category=platform, media_type=media_type, from_cache=True)
            return
        except Exception as exc:
            logger.info("Keshdagi file_id yaroqsiz bo'ldi, qayta yuklanadi: %s", exc)

    status_msg: Message | None = None
    try:
        async with ctx.limiter.acquire(user_id):
            status_msg = await message.reply(texts.DOWNLOADING_VIDEO_TEXT)
            ctx.config.temp_dir.mkdir(parents=True, exist_ok=True)

            with tempfile.TemporaryDirectory(dir=ctx.config.temp_dir, prefix=f"{platform}_") as tmp:
                items = await ctx.downloader.download_social_media(url, platform, Path(tmp))

                if len(items) == 1:
                    item = items[0]
                    caption = ctx.build_caption(item.title)
                    if item.media_type == "photo":
                        await bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_PHOTO)
                        sent = await message.reply_photo(
                            photo=FSInputFile(item.path),
                            caption=caption,
                        )
                        if sent.photo:
                            await ctx.db.set_cached_media(
                                url_id=url_id,
                                variant="default",
                                media_type="photo",
                                file_id=sent.photo[-1].file_id,
                                title=item.title,
                            )
                        await ctx.db.record_job(user_id=user_id, category=platform, media_type="photo")
                    else:
                        await bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_VIDEO)
                        sent = await message.reply_video(
                            video=FSInputFile(item.path),
                            caption=caption,
                            duration=item.duration,
                            width=item.width,
                            height=item.height,
                            supports_streaming=True,
                            reply_markup=post_video_actions_keyboard(
                                url_id=url_id, include_audio=True, include_round=True
                            ),
                        )
                        if sent.video:
                            await ctx.db.set_cached_media(
                                url_id=url_id,
                                variant="default",
                                media_type="video",
                                file_id=sent.video.file_id,
                                title=item.title,
                            )
                        await ctx.db.record_job(user_id=user_id, category=platform, media_type="video")
                else:
                    # Carousel album (2..10 items)
                    await bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_VIDEO)
                    caption = ctx.build_caption(items[0].title)
                    media_group = []
                    for idx, item in enumerate(items):
                        item_caption = caption if idx == 0 else None
                        if item.media_type == "photo":
                            media_group.append(
                                InputMediaPhoto(media=FSInputFile(item.path), caption=item_caption)
                            )
                        else:
                            media_group.append(
                                InputMediaVideo(
                                    media=FSInputFile(item.path),
                                    caption=item_caption,
                                    duration=item.duration,
                                    width=item.width,
                                    height=item.height,
                                    supports_streaming=True,
                                )
                            )
                    await message.reply_media_group(media=media_group)
                    await ctx.db.record_job(user_id=user_id, category=platform, media_type="carousel")

            await _safe_delete(status_msg)

    except UserBusyError:
        await message.reply(texts.BUSY_USER_TEXT)
    except UserCooldownError:
        await message.reply(texts.COOLDOWN_TEXT)
    except PrivateOrLoginRequiredError:
        await _edit_or_reply(message, status_msg, texts.INSTAGRAM_PRIVATE_OR_STORIES_TEXT)
    except FileTooLargeError:
        await _edit_or_reply(message, status_msg, texts.FILE_TOO_LARGE_UPLOAD_TEXT)
    except MediaDownloadError as exc:
        logger.warning("%s yuklash xatosi (url=%s): %s", platform, url, exc)
        await _edit_or_reply(message, status_msg, texts.GENERIC_ERROR_TEXT)
    except Exception as exc:
        logger.exception("%s yuklashda kutilmagan xato: %s", platform, exc)
        await _edit_or_reply(message, status_msg, texts.GENERIC_ERROR_TEXT)


@router.callback_query(F.data.startswith("yt:"))
async def handle_youtube_quality_callback(callback: CallbackQuery, bot: Bot, ctx: AppContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        return

    parts = callback.data.split(":")
    if len(parts) != 3 or not parts[1].isdigit():
        await callback.answer(texts.LINK_EXPIRED_TEXT, show_alert=True)
        return

    height = int(parts[1])
    url_id = parts[2]
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    stored = await ctx.db.get_url(url_id)
    if not stored:
        await callback.answer(texts.LINK_EXPIRED_TEXT, show_alert=True)
        return
    url, platform = stored

    await callback.answer()

    # Check cache
    variant = f"yt_{height}"
    cached = await ctx.db.get_cached_media(url_id, variant)
    if cached:
        _, file_id, cached_title = cached
        try:
            await bot.send_video(
                chat_id=chat_id,
                video=file_id,
                caption=ctx.build_caption(cached_title),
                supports_streaming=True,
                reply_markup=post_video_actions_keyboard(
                    url_id=url_id, include_audio=False, include_round=True
                ),
            )
            await ctx.db.record_job(user_id=user_id, category=platform, media_type="video", from_cache=True)
            return
        except Exception as exc:
            logger.info("YouTube keshdagi file_id yaroqsiz: %s", exc)

    status_msg: Message | None = None
    try:
        async with ctx.limiter.acquire(user_id):
            status_msg = await bot.send_message(
                chat_id=chat_id,
                text=f"{texts.DOWNLOADING_VIDEO_TEXT} ({height}p)",
            )
            ctx.config.temp_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=ctx.config.temp_dir, prefix="yt_") as tmp:
                media = await ctx.downloader.download_youtube_video(url, height, Path(tmp))

                await bot.send_chat_action(chat_id, ChatAction.UPLOAD_VIDEO)
                sent = await bot.send_video(
                    chat_id=chat_id,
                    video=FSInputFile(media.path),
                    caption=ctx.build_caption(media.title),
                    duration=media.duration,
                    width=media.width,
                    height=media.height,
                    supports_streaming=True,
                    reply_markup=post_video_actions_keyboard(
                        url_id=url_id, include_audio=False, include_round=True
                    ),
                )
                if sent.video:
                    await ctx.db.set_cached_media(
                        url_id=url_id,
                        variant=variant,
                        media_type="video",
                        file_id=sent.video.file_id,
                        title=media.title,
                    )
                await ctx.db.record_job(user_id=user_id, category=platform, media_type="video")

            await _safe_delete(status_msg)

    except UserBusyError:
        await bot.send_message(chat_id=chat_id, text=texts.BUSY_USER_TEXT)
    except UserCooldownError:
        await bot.send_message(chat_id=chat_id, text=texts.COOLDOWN_TEXT)
    except FileTooLargeError:
        await _safe_edit_or_send_chat(bot, chat_id, status_msg, texts.FILE_TOO_LARGE_UPLOAD_TEXT)
    except MediaDownloadError as exc:
        logger.warning("YouTube video yuklash xatosi (%sp): %s", height, exc)
        await _safe_edit_or_send_chat(bot, chat_id, status_msg, texts.GENERIC_ERROR_TEXT)
    except Exception as exc:
        logger.exception("YouTube video yuklashda kutilmagan xato: %s", exc)
        await _safe_edit_or_send_chat(bot, chat_id, status_msg, texts.GENERIC_ERROR_TEXT)


@router.callback_query(F.data.startswith("aud:"))
async def handle_audio_callback(callback: CallbackQuery, bot: Bot, ctx: AppContext) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        return

    url_id = callback.data.split(":", 1)[1]
    user_id = callback.from_user.id
    chat_id = callback.message.chat.id

    stored = await ctx.db.get_url(url_id)
    if not stored:
        await callback.answer(texts.LINK_EXPIRED_TEXT, show_alert=True)
        return
    url, platform = stored

    await callback.answer()

    cached = await ctx.db.get_cached_media(url_id, "audio")
    if cached:
        _, file_id, cached_title = cached
        try:
            await bot.send_audio(
                chat_id=chat_id,
                audio=file_id,
                caption=ctx.build_caption(cached_title),
            )
            await ctx.db.record_job(user_id=user_id, category=platform, media_type="audio", from_cache=True)
            return
        except Exception as exc:
            logger.info("Audio keshdagi file_id yaroqsiz: %s", exc)

    status_msg: Message | None = None
    try:
        async with ctx.limiter.acquire(user_id):
            status_msg = await bot.send_message(chat_id=chat_id, text=texts.DOWNLOADING_AUDIO_TEXT)
            ctx.config.temp_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=ctx.config.temp_dir, prefix="aud_") as tmp:
                media = await ctx.downloader.download_audio_mp3(url, Path(tmp))

                await bot.send_chat_action(chat_id, ChatAction.UPLOAD_DOCUMENT)
                sent = await bot.send_audio(
                    chat_id=chat_id,
                    audio=FSInputFile(media.path),
                    title=media.title or "Audio",
                    duration=media.duration,
                    caption=ctx.build_caption(media.title),
                )
                if sent.audio:
                    await ctx.db.set_cached_media(
                        url_id=url_id,
                        variant="audio",
                        media_type="audio",
                        file_id=sent.audio.file_id,
                        title=media.title,
                    )
                await ctx.db.record_job(user_id=user_id, category=platform, media_type="audio")

            await _safe_delete(status_msg)

    except UserBusyError:
        await bot.send_message(chat_id=chat_id, text=texts.BUSY_USER_TEXT)
    except UserCooldownError:
        await bot.send_message(chat_id=chat_id, text=texts.COOLDOWN_TEXT)
    except PrivateOrLoginRequiredError:
        await _safe_edit_or_send_chat(bot, chat_id, status_msg, texts.INSTAGRAM_PRIVATE_OR_STORIES_TEXT)
    except FileTooLargeError:
        await _safe_edit_or_send_chat(bot, chat_id, status_msg, texts.FILE_TOO_LARGE_UPLOAD_TEXT)
    except MediaDownloadError as exc:
        logger.warning("Audio yuklash xatosi (url=%s): %s", url, exc)
        await _safe_edit_or_send_chat(bot, chat_id, status_msg, texts.GENERIC_ERROR_TEXT)
    except Exception as exc:
        logger.exception("Audio yuklashda kutilmagan xato: %s", exc)
        await _safe_edit_or_send_chat(bot, chat_id, status_msg, texts.GENERIC_ERROR_TEXT)


@router.callback_query(F.data == "rnd:msg")
async def handle_round_from_message_callback(
    callback: CallbackQuery,
    bot: Bot,
    ctx: AppContext,
) -> None:
    if not callback.from_user or not callback.message:
        return

    msg = callback.message
    if not isinstance(msg, Message) or not msg.video:
        await callback.answer(texts.ROUND_ERROR_TEXT, show_alert=True)
        return

    await callback.answer()
    await convert_telegram_file_to_video_note(
        bot=bot,
        chat_id=msg.chat.id,
        user_id=callback.from_user.id,
        file_id=msg.video.file_id,
        file_size=msg.video.file_size,
        ctx=ctx,
        reply_to_message_id=msg.message_id,
    )


async def _safe_delete(msg: Message | None) -> None:
    if msg is None:
        return
    try:
        await msg.delete()
    except Exception:
        pass


async def _edit_or_reply(origin: Message, status_msg: Message | None, text: str) -> None:
    if status_msg is not None:
        try:
            await status_msg.edit_text(text)
            return
        except Exception:
            pass
    await origin.reply(text)


async def _safe_edit_or_send_chat(
    bot: Bot,
    chat_id: int,
    status_msg: Message | None,
    text: str,
) -> None:
    if status_msg is not None:
        try:
            await status_msg.edit_text(text)
            return
        except Exception:
            pass
    await bot.send_message(chat_id=chat_id, text=text)
