from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator


class UserBusyError(Exception):
    """Raised when a user already has an active job in progress."""


class UserCooldownError(Exception):
    """Raised when a user sends requests faster than the cooldown interval."""


class JobLimiter:
    """Enforces 1 active job per user, short cooldown, and global concurrency limit."""

    def __init__(self, max_concurrent_jobs: int = 3, cooldown_seconds: float = 3.0) -> None:
        self.max_concurrent_jobs = max_concurrent_jobs
        self.cooldown_seconds = cooldown_seconds
        self._semaphore = asyncio.Semaphore(max_concurrent_jobs)
        self._active_users: set[int] = set()
        self._last_finished: dict[int, float] = {}
        self._active_global = 0

    @property
    def active_jobs(self) -> int:
        return self._active_global

    def is_user_busy(self, user_id: int) -> bool:
        return user_id in self._active_users

    @asynccontextmanager
    async def acquire(self, user_id: int) -> AsyncIterator[None]:
        if user_id in self._active_users:
            raise UserBusyError()

        now = time.monotonic()
        last = self._last_finished.get(user_id)
        if last is not None and (now - last) < self.cooldown_seconds:
            raise UserCooldownError()

        self._active_users.add(user_id)
        try:
            async with self._semaphore:
                self._active_global += 1
                try:
                    yield
                finally:
                    self._active_global -= 1
        finally:
            self._active_users.discard(user_id)
            self._last_finished[user_id] = time.monotonic()
