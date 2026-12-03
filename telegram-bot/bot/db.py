from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite


@dataclass(slots=True)
class StatsSnapshot:
    users_count: int
    total_jobs: int
    youtube_jobs: int
    instagram_jobs: int
    pinterest_jobs: int
    round_jobs: int
    ai_jobs: int
    cache_count: int


def make_url_id(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                created_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                media_type TEXT NOT NULL,
                from_cache INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS url_store (
                url_id TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                platform TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS media_cache (
                cache_key TEXT PRIMARY KEY,
                media_type TEXT NOT NULL,
                file_id TEXT NOT NULL,
                title TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("Database is not initialized")
        return self._conn

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    async def touch_user(self, user_id: int, username: str | None, first_name: str | None) -> None:
        now = self._now()
        await self.conn.execute(
            """
            INSERT INTO users (user_id, username, first_name, created_at, last_seen_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_seen_at = excluded.last_seen_at
            """,
            (user_id, username, first_name, now, now),
        )
        await self.conn.commit()

    async def save_url(self, url: str, platform: str) -> str:
        url_id = make_url_id(url)
        await self.conn.execute(
            """
            INSERT INTO url_store (url_id, url, platform, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(url_id) DO UPDATE SET
                url = excluded.url,
                platform = excluded.platform
            """,
            (url_id, url, platform, self._now()),
        )
        await self.conn.commit()
        return url_id

    async def get_url(self, url_id: str) -> tuple[str, str] | None:
        cursor = await self.conn.execute(
            "SELECT url, platform FROM url_store WHERE url_id = ?",
            (url_id,),
        )
        row = await cursor.fetchone()
        await cursor.close()
        if row is None:
            return None
        return str(row[0]), str(row[1])

    async def get_cached_media(self, url_id: str, variant: str) -> tuple[str, str, str | None] | None:
        cache_key = f"{url_id}:{variant}"
        cursor = await self.conn.execute(
            "SELECT media_type, file_id, title FROM media_cache WHERE cache_key = ?",
            (cache_key,),
        )
        row = await cursor.fetchone()
        await cursor.close()
        if row is None:
            return None
        return str(row[0]), str(row[1]), (str(row[2]) if row[2] is not None else None)

    async def set_cached_media(
        self,
        url_id: str,
        variant: str,
        media_type: str,
        file_id: str,
        title: str | None = None,
    ) -> None:
        cache_key = f"{url_id}:{variant}"
        await self.conn.execute(
            """
            INSERT INTO media_cache (cache_key, media_type, file_id, title, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                media_type = excluded.media_type,
                file_id = excluded.file_id,
                title = excluded.title,
                created_at = excluded.created_at
            """,
            (cache_key, media_type, file_id, title, self._now()),
        )
        await self.conn.commit()

    async def record_job(
        self,
        user_id: int,
        category: str,
        media_type: str,
        from_cache: bool = False,
    ) -> None:
        await self.conn.execute(
            """
            INSERT INTO jobs (user_id, category, media_type, from_cache, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, category, media_type, 1 if from_cache else 0, self._now()),
        )
        await self.conn.commit()

    async def get_stats(self) -> StatsSnapshot:
        async def scalar(query: str, params: tuple = ()) -> int:
            cursor = await self.conn.execute(query, params)
            row = await cursor.fetchone()
            await cursor.close()
            return int(row[0]) if row and row[0] is not None else 0

        return StatsSnapshot(
            users_count=await scalar("SELECT COUNT(*) FROM users"),
            total_jobs=await scalar("SELECT COUNT(*) FROM jobs"),
            youtube_jobs=await scalar("SELECT COUNT(*) FROM jobs WHERE category = 'youtube'"),
            instagram_jobs=await scalar("SELECT COUNT(*) FROM jobs WHERE category = 'instagram'"),
            pinterest_jobs=await scalar("SELECT COUNT(*) FROM jobs WHERE category = 'pinterest'"),
            round_jobs=await scalar("SELECT COUNT(*) FROM jobs WHERE category = 'round'"),
            ai_jobs=await scalar("SELECT COUNT(*) FROM jobs WHERE category = 'ai'"),
            cache_count=await scalar("SELECT COUNT(*) FROM media_cache"),
        )
