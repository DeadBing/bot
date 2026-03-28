import logging

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, PreCheckoutQuery, LabeledPrice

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
        return "—"
    s = dt if isinstance(dt, str) else str(dt)
    return s[:10]


def _kb(message: Message):
    return user_menu(message.from_user.id)


async def _send_invoice(message: Message) -> None:
    """Send a Telegram Stars invoice for proxy subscription."""
    await message.answer_invoice(
        title="Подписка на прокси",
        description="30 дней доступа к персональному прокси-серверу",
        payload=f"sub_{message.from_user.id}",
        currency="XTR",
        prices=[LabeledPrice(label="Подписка 30 дней", amount=config.SUBSCRIPTION_PRICE_STARS)],
    )


# ── /start ───────────────────────────────────────────────


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)

    if user is None:
        # New user — create as pending, send invoice
        secret = generate_secret()
        await db.create_pending_user(
            telegram_id=message.from_user.id,
            secret=secret,
            telegram_username=message.from_user.username,
            telegram_first_name=message.from_user.first_name,
        )
        await message.answer(texts.START_WELCOME, reply_markup=_kb(message))
        await _send_invoice(message)
        logger.info("New pending user: %s (%d)", message.from_user.username, message.from_user.id)

    elif user.status == "pending":
        await message.answer(texts.START_PENDING, reply_markup=_kb(message))
        await _send_invoice(message)

    elif user.status == "active":
        link = _make_link(user.secret)
        expires = _format_date(user.expires_at)
        await message.answer(
            texts.ALREADY_ACTIVE.format(link=link, expires=expires),
            reply_markup=_kb(message),
        )

    elif user.status in ("revoked", "expired"):
        await message.answer(texts.EXPIRED_CAN_RENEW, reply_markup=_kb(message))
        await _send_invoice(message)

    elif user.status == "deleted":
        # Re-create as pending
        new_secret = generate_secret()
        await db.reactivate_user(user.id, new_secret, days=0)
        await db.update_user_status(user.id, "pending")
        await message.answer(texts.START_WELCOME, reply_markup=_kb(message))
        await _send_invoice(message)


# ── Payment handlers ─────────────────────────────────────


@router.pre_checkout_query()
async def on_pre_checkout(query: PreCheckoutQuery) -> None:
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def on_successful_payment(message: Message, db: Database) -> None:
    payment = message.successful_payment
    logger.info(
        "Payment received: %s %s from user %d, payload=%s",
        payment.total_amount, payment.currency,
        message.from_user.id, payment.invoice_payload,
    )

    user = await db.get_user_by_telegram_id(message.from_user.id)
    if not user:
        logger.error("Payment from unknown user %d", message.from_user.id)
        return

    # Activate the user
    if user.status == "active":
        # Already active — extend by 30 days
        await db.set_subscription(user.id, days=30)
    else:
        # Pending/revoked/expired — activate with 30 days
        await db.activate_user(user.id, days=30)

    await regenerate_proxy_config(db)
    await reload_proxy()

    # Re-fetch to get updated expires_at
    user = await db.get_user_by_telegram_id(message.from_user.id)
    link = _make_link(user.secret)
    expires = _format_date(user.expires_at)

    await message.answer(
        texts.PAYMENT_SUCCESS.format(
            link=link, expires=expires, max_conns=config.MAX_CONNECTIONS_PER_USER
        ),
        reply_markup=_kb(message),
    )
    logger.info("User activated after payment: %s (%d)", user.display_name, user.telegram_id)


# ── Button handlers ──────────────────────────────────────


@router.message(F.text == BTN_MY_PROXY)
@router.message(Command("myproxy"))
async def cmd_myproxy(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)

    if not user or user.status == "deleted":
        await message.answer(texts.MY_PROXY_NO_KEY)
        return

    if user.status == "pending":
        await message.answer(texts.START_PENDING)
        await _send_invoice(message)
    elif user.status == "active":
        link = _make_link(user.secret)
        expires = _format_date(user.expires_at)
        await message.answer(
            texts.MY_PROXY.format(
                link=link, status=texts.STATUS_ACTIVE, expires=expires
            )
        )
    elif user.status == "expired":
        await message.answer(texts.EXPIRED_CAN_RENEW)
        await _send_invoice(message)
    elif user.status == "revoked":
        await message.answer(texts.REVOKED_MESSAGE)


@router.message(F.text == BTN_STATUS)
async def btn_status(message: Message, db: Database) -> None:
    user = await db.get_user_by_telegram_id(message.from_user.id)
    if not user or user.status == "deleted":
        await message.answer(texts.MY_PROXY_NO_KEY)
        return

    if user.status == "pending":
        status_text = texts.STATUS_PENDING
    elif user.status == "active":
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
