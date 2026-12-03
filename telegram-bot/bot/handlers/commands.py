from __future__ import annotations

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from bot import texts
from bot.context import AppContext

router = Router(name="commands")
router.message.filter(F.chat.type == ChatType.PRIVATE)


@router.message(CommandStart())
async def cmd_start(message: Message, ctx: AppContext) -> None:
    if message.from_user:
        await ctx.db.touch_user(
            user_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
        )
    await message.answer(texts.START_TEXT)


@router.message(Command("help"))
async def cmd_help(message: Message, ctx: AppContext) -> None:
    if message.from_user:
        await ctx.db.touch_user(
            user_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
        )
    await message.answer(texts.HELP_TEXT)


@router.message(Command("reset"))
async def cmd_reset(message: Message, ctx: AppContext) -> None:
    if message.from_user and ctx.ai_advisor is not None:
        ctx.ai_advisor.reset_history(message.from_user.id)
    await message.answer(texts.AI_RESET_TEXT)


@router.message(Command("voice"))
async def cmd_voice(message: Message, ctx: AppContext) -> None:
    if not message.from_user or ctx.ai_advisor is None:
        return
    enabled = ctx.ai_advisor.toggle_voice(message.from_user.id)
    await message.answer(texts.VOICE_ENABLED_TEXT if enabled else texts.VOICE_DISABLED_TEXT)


@router.message(Command("stats"))
async def cmd_stats(message: Message, ctx: AppContext) -> None:
    if not message.from_user or message.from_user.id not in ctx.config.admin_ids:
        return

    snap = await ctx.db.get_stats()
    await message.answer(
        texts.STATS_TEXT.format(
            users_count=snap.users_count,
            total_jobs=snap.total_jobs,
            ai_jobs=snap.ai_jobs,
            youtube_jobs=snap.youtube_jobs,
            instagram_jobs=snap.instagram_jobs,
            pinterest_jobs=snap.pinterest_jobs,
            round_jobs=snap.round_jobs,
            cache_count=snap.cache_count,
            active_jobs=ctx.limiter.active_jobs,
            max_jobs=ctx.config.max_concurrent_jobs,
        )
    )
