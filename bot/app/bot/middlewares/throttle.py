import time
from collections import defaultdict
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message


class ThrottleMiddleware(BaseMiddleware):
    """Rate limiting middleware: max `max_calls` messages per `period` seconds."""

    def __init__(self, period: float = 10.0, max_calls: int = 3):
        self._period = period
        self._max_calls = max_calls
        self._user_calls: dict[int, list[float]] = defaultdict(list)

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        if not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        now = time.monotonic()

        # Remove expired entries
        self._user_calls[user_id] = [
            t for t in self._user_calls[user_id] if now - t < self._period
        ]

        if len(self._user_calls[user_id]) >= self._max_calls:
            return  # Silently drop

        self._user_calls[user_id].append(now)
        return await handler(event, data)
