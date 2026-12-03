from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.config import Config
from bot.context import AppContext
from bot.db import Database
from bot.handlers import commands, links, video_note
from bot.limiter import JobLimiter
from bot.services.downloader import MediaDownloader
from bot.services.video_note import check_ffmpeg_available


async def main() -> None:
    config = Config.from_env()
    logging.basicConfig(
        level=getattr(logging, config.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    logger = logging.getLogger("main")

    if not check_ffmpeg_available():
        logger.warning(
            "DIQQAT: ffmpeg yoki ffprobe tizim PATH'ida topilmadi! "
            "YouTube video/audio birlashtirish, MP3 ajratish va dumaloq video funksiyalari "
            "ishlashi uchun ffmpeg o'rnatilgan bo'lishi shart."
        )

    db = Database(config.db_path)
    await db.init()

    downloader = MediaDownloader(
        max_upload_bytes=config.max_upload_bytes,
        cookies_file=config.cookies_file,
    )
    limiter = JobLimiter(
        max_concurrent_jobs=config.max_concurrent_jobs,
        cooldown_seconds=config.user_cooldown_seconds,
    )

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    me = await bot.get_me()
    logger.info("Bot ishga tushdi: @%s (id=%s)", me.username, me.id)

    ctx = AppContext(
        config=config,
        db=db,
        downloader=downloader,
        limiter=limiter,
        bot_username=me.username,
    )

    dp = Dispatcher()
    dp["ctx"] = ctx
    dp.include_router(commands.router)
    dp.include_router(video_note.router)
    dp.include_router(links.router)

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        logger.info("Bot to'xtatilmoqda...")
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
