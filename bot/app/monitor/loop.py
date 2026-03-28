import asyncio
import logging

from aiogram import Bot

from app import config
from app.db.database import Database
from app.monitor.metrics import get_user_connection_counts
from app.monitor.checker import check_abuse

logger = logging.getLogger(__name__)


async def monitor_loop(db: Database, bot: Bot) -> None:
    """Background loop that periodically checks for connection abuse."""
    logger.info(
        "Monitor started: checking every %ds, limit %d conns/user",
        config.MONITOR_INTERVAL,
        config.MAX_CONNECTIONS_PER_USER,
    )

    while True:
        try:
            user_connections = await get_user_connection_counts(
                config.PROXY_PORT, config.PROXY_CONTAINER_NAME
            )
            if user_connections:
                await check_abuse(db, bot, user_connections)
        except Exception:
            logger.exception("Error in monitor loop")

        await asyncio.sleep(config.MONITOR_INTERVAL)
