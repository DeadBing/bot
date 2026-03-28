from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from app import config
from app.db.database import Database
from app.bot.handlers import user, admin
from app.bot.middlewares.throttle import ThrottleMiddleware


def create_bot() -> Bot:
    return Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=None),
    )


def create_dispatcher(db: Database) -> Dispatcher:
    dp = Dispatcher()

    # Inject db into every handler via middleware data
    dp["db"] = db

    # Rate limiting
    dp.message.middleware(ThrottleMiddleware(period=10.0, max_calls=3))

    # Register routers
    dp.include_router(user.router)
    dp.include_router(admin.router)

    return dp
