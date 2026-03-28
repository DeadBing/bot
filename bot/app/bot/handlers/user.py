import logging

from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from app import config
from app.db.database import Database
from app.proxy.secret_gen import generate_secret
from app.proxy.link_gen import generate_proxy_link
from app.proxy.config_gen import regenerate_proxy_config
from app.proxy.reload import reload_proxy
from app.bot import texts

logger = logging.getLogger(__name__)

router = Router(name="user")


def _make_link(secret: str) -> str:
    return generate_proxy_link(
        config.SERVER_IP, config.PROXY_PORT, secret, config.TLS_DOMAIN
    )


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)

    if user is None:
        # New user
        secret = generate_secret()
        user = await db.create_user(
            telegram_id=message.from_user.id,
            secret=secret,
            telegram_username=message.from_user.username,
            telegram_first_name=message.from_user.first_name,
        )
        await regenerate_proxy_config(db)
        await reload_proxy()

        link = _make_link(user.secret)
        await message.answer(
            texts.WELCOME.format(link=link, max_conns=config.MAX_CONNECTIONS_PER_USER)
        )
        logger.info("New user registered: %s (%d)", user.display_name, user.telegram_id)

    elif user.status == "active":
        link = _make_link(user.secret)
        await message.answer(texts.ALREADY_ACTIVE.format(link=link))

    elif user.status == "revoked":
        await message.answer(texts.REVOKED_MESSAGE)

    elif user.status == "deleted":
        # Re-activate with a new secret
        new_secret = generate_secret()
        await db.reactivate_user(user.id, new_secret)
        await regenerate_proxy_config(db)
        await reload_proxy()

        link = _make_link(new_secret)
        await message.answer(
            texts.DELETED_WELCOME_BACK.format(
                link=link, max_conns=config.MAX_CONNECTIONS_PER_USER
            )
        )
        logger.info("User reactivated: %s (%d)", user.display_name, user.telegram_id)


@router.message(Command("myproxy"))
async def cmd_myproxy(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)

    if not user or user.status == "deleted":
        await message.answer(texts.MY_PROXY_NO_KEY)
        return

    if user.status == "active":
        link = _make_link(user.secret)
        await message.answer(
            texts.MY_PROXY.format(link=link, status=texts.STATUS_ACTIVE)
        )
    elif user.status == "revoked":
        await message.answer(texts.REVOKED_MESSAGE)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP)
