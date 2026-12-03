from __future__ import annotations

import html
from dataclasses import dataclass

from bot import texts
from bot.config import Config
from bot.db import Database
from bot.limiter import JobLimiter
from bot.services.ai_advisor import InCruisesAIAdvisor
from bot.services.downloader import MediaDownloader


@dataclass(slots=True)
class AppContext:
    config: Config
    db: Database
    downloader: MediaDownloader
    limiter: JobLimiter
    ai_advisor: InCruisesAIAdvisor | None = None
    bot_username: str | None = None

    def build_caption(self, title: str | None = None) -> str | None:
        signature = texts.format_signature(
            show_signature=self.config.show_signature,
            bot_username=self.bot_username,
            template=self.config.signature_template,
        )
        clean_title = html.escape(title.strip()) if title and title.strip() else ""
        if clean_title:
            max_title_len = 900 - len(signature)
            if len(clean_title) > max_title_len:
                clean_title = clean_title[: max_title_len - 1] + "…"
            return f"<b>{clean_title}</b>{signature}"
        return signature.lstrip() or None
