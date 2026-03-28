import asyncio
import logging
import os

from app import config
from app.db.database import Database
from app.bot.create import create_bot, create_dispatcher
from app.proxy.config_gen import regenerate_proxy_config
from app.proxy.reload import reload_proxy
from app.monitor.loop import monitor_loop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    logger.info("Starting MTProxy Manager Bot")

    # Ensure data directory exists
    os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
    os.makedirs(os.path.dirname(config.PROXY_CONFIG_PATH), exist_ok=True)

    # Initialize database
    db = Database(config.DB_PATH)
    await db.initialize()

    # Generate proxy config from current DB state (sync on startup)
    await regenerate_proxy_config(db)
    await reload_proxy()

    # Create bot and dispatcher
    bot = create_bot()
    dp = create_dispatcher(db)

    # Start monitoring in background
    monitor_task = asyncio.create_task(monitor_loop(db, bot))

    logger.info("Bot is starting polling...")
    try:
        await dp.start_polling(bot)
    finally:
        logger.info("Shutting down...")
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            pass
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
