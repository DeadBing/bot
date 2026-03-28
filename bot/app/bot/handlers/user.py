import logging

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from app import config
from app.db.database import Database
from app.proxy.secret_gen import generate_secret
from app.proxy.link_gen import generate_proxy_link
from app.proxy.config_gen import regenerate_proxy_config
from app.proxy.reload import reload_proxy
from app.bot import texts
from app.bot.keyboards.reply import BTN_MY_PROXY, BTN_STATUS, BTN_HELP, user_menu

logger = logging.getLogger(__name__)

router = Router(name="user")


def _make_link(secret: str) -> str:
    return generate_proxy_link(
        config.SERVER_IP, config.PROXY_PORT, secret, config.TLS_DOMAIN
    )


def _format_date(dt) -> str:
    if dt is None:
        return "бессрочно"
    s = dt if isinstance(dt, str) else str(dt)
    return s[:10]


def _kb(message: Message):
    return user_menu(message.from_user.id)


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)

    if user is None:
        # New user — 30-day subscription
        secret = generate_secret()
        user = await db.create_user(
            telegram_id=message.from_user.id,
            secret=secret,
            days=30,
            telegram_username=message.from_user.username,
            telegram_first_name=message.from_user.first_name,
        )
        await regenerate_proxy_config(db)
        await reload_proxy()

        link = _make_link(user.secret)
        expires = _format_date(user.expires_at)
        await message.answer(
            texts.WELCOME.format(
                link=link, max_conns=config.MAX_CONNECTIONS_PER_USER, expires=expires
            ),
            reply_markup=_kb(message),
        )
        logger.info("New user registered: %s (%d)", user.display_name, user.telegram_id)

    elif user.status == "active":
        link = _make_link(user.secret)
        expires = _format_date(user.expires_at)
        await message.answer(
            texts.ALREADY_ACTIVE.format(link=link, expires=expires),
            reply_markup=_kb(message),
        )

    elif user.status in ("revoked", "expired"):
        await message.answer(texts.REVOKED_MESSAGE, reply_markup=_kb(message))

    elif user.status == "deleted":
        new_secret = generate_secret()
        await db.reactivate_user(user.id, new_secret, days=30)
        user = await db.get_user_by_telegram_id(message.from_user.id)
        await regenerate_proxy_config(db)
        await reload_proxy()

        link = _make_link(new_secret)
        expires = _format_date(user.expires_at)
        await message.answer(
            texts.DELETED_WELCOME_BACK.format(
                link=link, max_conns=config.MAX_CONNECTIONS_PER_USER, expires=expires
            ),
            reply_markup=_kb(message),
        )
        logger.info("User reactivated: %s (%d)", user.display_name, user.telegram_id)


# ── Button handlers (reply keyboard text) ────────────────


@router.message(F.text == BTN_MY_PROXY)
@router.message(Command("myproxy"))
async def cmd_myproxy(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)

    if not user or user.status == "deleted":
        await message.answer(texts.MY_PROXY_NO_KEY)
        return

    if user.status == "active":
        link = _make_link(user.secret)
        expires = _format_date(user.expires_at)
        await message.answer(
            texts.MY_PROXY.format(
                link=link, status=texts.STATUS_ACTIVE, expires=expires
            )
        )
    elif user.status == "expired":
        await message.answer(texts.EXPIRED_MESSAGE)
    elif user.status == "revoked":
        await message.answer(texts.REVOKED_MESSAGE)


@router.message(F.text == BTN_STATUS)
async def btn_status(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)
    if not user or user.status == "deleted":
        await message.answer(texts.MY_PROXY_NO_KEY)
        return

    if user.status == "active":
        status_text = texts.STATUS_ACTIVE
    elif user.status == "expired":
        status_text = texts.STATUS_EXPIRED
    else:
        status_text = texts.STATUS_REVOKED

    created = _format_date(user.created_at)
    expires = _format_date(user.expires_at)
    await message.answer(
        texts.STATUS_INFO.format(
            status=status_text, created_at=created, expires_at=expires
        )
    )


@router.message(F.text == BTN_HELP)
@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP)
