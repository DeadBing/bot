import asyncio
import logging

from aiogram import Bot

from app import config
from app.db.database import Database
from app.proxy.config_gen import regenerate_proxy_config
from app.proxy.reload import reload_proxy
from app.monitor.metrics import get_user_connection_counts
from app.monitor.checker import check_abuse

logger = logging.getLogger(__name__)


async def check_expired_subscriptions(db: Database, bot: Bot) -> None:
    """Revoke users whose subscription has expired."""
    expired_users = await db.get_expired_active_users()
    if not expired_users:
        return

    for user in expired_users:
        logger.info(
            "Subscription expired for %s (%d), revoking",
            user.display_name,
            user.telegram_id,
        )
        await db.update_user_status(user.id, "expired", reason="expired")

        try:
            await bot.send_message(
                user.telegram_id,
                "⏰ Срок вашей подписки истёк.\n"
                "Обратитесь к администратору для продления.",
            )
        except Exception:
            logger.warning(
                "Could not notify user %d about expiration", user.telegram_id
            )

    # Regenerate config once after processing all expired users
    await regenerate_proxy_config(db)
    await reload_proxy()
    logger.info("Revoked %d expired users", len(expired_users))


async def monitor_loop(db: Database, bot: Bot) -> None:
    """Background loop that checks for expired subscriptions and connection abuse."""
    logger.info(
        "Monitor started: checking every %ds, limit %d conns/user",
        config.MONITOR_INTERVAL,
        config.MAX_CONNECTIONS_PER_USER,
    )

    while True:
        try:
            # Check expired subscriptions
            await check_expired_subscriptions(db, bot)

            # Check connection abuse
            user_connections = await get_user_connection_counts(
                config.PROXY_PORT, config.PROXY_CONTAINER_NAME
            )
            if user_connections:
                await check_abuse(db, bot, user_connections)
        except Exception:
            logger.exception("Error in monitor loop")

        await asyncio.sleep(config.MONITOR_INTERVAL)
