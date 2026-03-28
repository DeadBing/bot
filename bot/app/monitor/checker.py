import logging
from typing import TYPE_CHECKING

from aiogram import Bot

from app import config
from app.proxy.config_gen import regenerate_proxy_config
from app.proxy.reload import reload_proxy

if TYPE_CHECKING:
    from app.db.database import Database

logger = logging.getLogger(__name__)


async def check_abuse(
    db: "Database",
    bot: Bot,
    user_connections: dict[str, int],
) -> None:
    """Check for users exceeding the connection limit and revoke them.

    Args:
        db: Database instance.
        bot: aiogram Bot instance (for sending notifications).
        user_connections: dict mapping proxy_name -> current connection count.
    """
    max_conns = config.MAX_CONNECTIONS_PER_USER
    need_reload = False

    for proxy_name, conn_count in user_connections.items():
        if proxy_name.startswith("_"):
            # Skip internal keys like _total
            continue

        if conn_count < max_conns:
            continue

        # User hit or exceeded the limit
        user = await db.get_user_by_proxy_name(proxy_name)
        if not user or user.status != "active":
            continue

        logger.warning(
            "Abuse detected: user %s (%s) has %d connections (limit: %d)",
            user.display_name,
            user.telegram_id,
            conn_count,
            max_conns,
        )

        # Record abuse event
        await db.record_abuse_event(user.id, conn_count)

        # Revoke the user
        await db.update_user_status(user.id, "revoked", reason="abuse")
        need_reload = True

        # Notify the user
        try:
            await bot.send_message(
                user.telegram_id,
                f"Ваш прокси-ключ отозван.\n"
                f"Причина: превышение лимита подключений "
                f"({conn_count}/{max_conns}).\n\n"
                f"Обратитесь к администратору для восстановления.",
            )
        except Exception:
            logger.exception(
                "Failed to notify user %s about revocation", user.telegram_id
            )

        # Notify admins
        for admin_id in config.ADMIN_IDS:
            try:
                await bot.send_message(
                    admin_id,
                    f"Пользователь {user.display_name} "
                    f"(ID: {user.telegram_id}) заблокирован.\n"
                    f"Подключений: {conn_count}/{max_conns}.",
                )
            except Exception:
                logger.exception("Failed to notify admin %s", admin_id)

    if need_reload:
        await regenerate_proxy_config(db)
        await reload_proxy()
