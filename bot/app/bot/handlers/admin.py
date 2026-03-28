import logging
import math

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app import config
from app.db.database import Database
from app.proxy.secret_gen import generate_secret
from app.proxy.link_gen import generate_proxy_link
from app.proxy.config_gen import regenerate_proxy_config
from app.proxy.reload import reload_proxy
from app.bot import texts
from app.bot.keyboards.reply import BTN_ADMIN
from app.bot.keyboards.inline import admin_panel, admin_user_list, admin_user_detail

logger = logging.getLogger(__name__)

router = Router(name="admin")

USERS_PER_PAGE = 10


def _is_admin(user_id: int) -> bool:
    return user_id in config.ADMIN_IDS


def _fmt_date(dt) -> str:
    if dt is None:
        return "—"
    s = dt if isinstance(dt, str) else str(dt)
    return s[:10]


# ── Entry point: button or command ───────────────────────


@router.message(F.text == BTN_ADMIN)
@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NO_PERMISSION)
        return
    await message.answer("⚙️ Админ-панель", reply_markup=admin_panel())


# ── Callback: back to panel ──────────────────────────────


@router.callback_query(F.data == "admin:panel")
async def cb_panel(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return
    await callback.message.edit_text("⚙️ Админ-панель", reply_markup=admin_panel())
    await callback.answer()


# ── Callback: statistics ─────────────────────────────────


@router.callback_query(F.data == "admin:stats")
async def cb_stats(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    total = await db.count_users()
    active = await db.count_users("active")
    pending = await db.count_users("pending")
    revoked = await db.count_users("revoked")
    expired = await db.count_users("expired")

    text = texts.ADMIN_STATS.format(
        total=total, active=active, pending=pending, revoked=revoked, expired=expired
    )

    back_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад в панель", callback_data="admin:panel")]
    ])
    await callback.message.edit_text(text, reply_markup=back_kb)
    await callback.answer()


# ── Callback: user list with pagination ──────────────────


@router.callback_query(F.data.startswith("admin:users:"))
async def cb_user_list(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    page = int(callback.data.split(":")[2])
    total = await db.count_users()
    total_pages = max(1, math.ceil(total / USERS_PER_PAGE))
    users = await db.get_all_users(limit=USERS_PER_PAGE, offset=page * USERS_PER_PAGE)

    text = f"👥 Пользователи ({total}):"
    if not users:
        text += "\n\nСписок пуст."

    keyboard = admin_user_list(users, page, total_pages)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


# ── Callback: user detail ────────────────────────────────


@router.callback_query(F.data.startswith("admin:info:"))
async def cb_user_info(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    await _show_user_info(callback, db, target_tg_id)
    await callback.answer()


# ── Callback: trial subscription (3 days) ────────────────


@router.callback_query(F.data.startswith("admin:trial:"))
async def cb_trial(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await callback.answer(texts.ADMIN_USER_NOT_FOUND, show_alert=True)
        return

    # If user is not active, reactivate with trial
    if user.status != "active":
        new_secret = generate_secret()
        await db.reactivate_user(user.id, new_secret, days=3)
        await regenerate_proxy_config(db)
        await reload_proxy()

        link = generate_proxy_link(
            config.SERVER_IP, config.PROXY_PORT, new_secret, config.TLS_DOMAIN
        )
        try:
            await callback.bot.send_message(
                target_tg_id,
                f"🎁 Вам выдана пробная подписка на 3 дня!\n\n"
                f"Ссылка для подключения:\n{link}\n\n"
                f"Лимит: {config.MAX_CONNECTIONS_PER_USER} подключений.",
            )
        except Exception:
            logger.warning("Could not notify user %d about trial", target_tg_id)
    else:
        # Already active — just set expiry to 3 days from now
        await db.set_subscription(user.id, days=3)

    await callback.answer(
        texts.ADMIN_TRIAL_GRANTED.format(display_name=user.display_name),
        show_alert=True,
    )
    await _show_user_info(callback, db, target_tg_id)


# ── Callback: extend subscription (+30 days) ─────────────


@router.callback_query(F.data.startswith("admin:extend:"))
async def cb_extend(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await callback.answer(texts.ADMIN_USER_NOT_FOUND, show_alert=True)
        return

    if user.status != "active":
        # Reactivate with 30 days
        new_secret = generate_secret()
        await db.reactivate_user(user.id, new_secret, days=30)
        await regenerate_proxy_config(db)
        await reload_proxy()

        link = generate_proxy_link(
            config.SERVER_IP, config.PROXY_PORT, new_secret, config.TLS_DOMAIN
        )
        try:
            await callback.bot.send_message(
                target_tg_id,
                f"✅ Ваша подписка продлена на 30 дней!\n\n"
                f"Ссылка для подключения:\n{link}\n\n"
                f"Лимит: {config.MAX_CONNECTIONS_PER_USER} подключений.",
            )
        except Exception:
            logger.warning("Could not notify user %d about extension", target_tg_id)
    else:
        # Already active — extend by 30 days from now
        await db.set_subscription(user.id, days=30)
        try:
            await callback.bot.send_message(
                target_tg_id,
                "✅ Ваша подписка продлена на 30 дней!",
            )
        except Exception:
            logger.warning("Could not notify user %d about extension", target_tg_id)

    await callback.answer("Подписка +30 дней", show_alert=True)
    await _show_user_info(callback, db, target_tg_id)


# ── Callback: revoke user ────────────────────────────────


@router.callback_query(F.data.startswith("admin:revoke:"))
async def cb_revoke(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await callback.answer(texts.ADMIN_USER_NOT_FOUND, show_alert=True)
        return
    if user.status == "revoked":
        await callback.answer(texts.ADMIN_USER_ALREADY_REVOKED, show_alert=True)
        return

    await db.update_user_status(user.id, "revoked", reason="admin")
    await regenerate_proxy_config(db)
    await reload_proxy()

    await callback.answer(f"Пользователь {user.display_name} заблокирован", show_alert=True)
    await _show_user_info(callback, db, target_tg_id)

    try:
        await callback.bot.send_message(
            target_tg_id,
            "⛔ Ваш прокси-ключ был отозван администратором.\n"
            "Обратитесь к администратору для восстановления.",
        )
    except Exception:
        logger.warning("Could not notify user %d about revocation", target_tg_id)


# ── Callback: restore user ──────────────────────────────


@router.callback_query(F.data.startswith("admin:restore:"))
async def cb_restore(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await callback.answer(texts.ADMIN_USER_NOT_FOUND, show_alert=True)
        return
    if user.status not in ("revoked", "expired", "pending"):
        await callback.answer(texts.ADMIN_USER_NOT_REVOKED, show_alert=True)
        return

    new_secret = generate_secret()
    await db.reactivate_user(user.id, new_secret, days=30)
    await regenerate_proxy_config(db)
    await reload_proxy()

    await callback.answer(f"Пользователь {user.display_name} восстановлен", show_alert=True)
    await _show_user_info(callback, db, target_tg_id)

    link = generate_proxy_link(
        config.SERVER_IP, config.PROXY_PORT, new_secret, config.TLS_DOMAIN
    )
    try:
        await callback.bot.send_message(
            target_tg_id,
            f"✅ Ваш прокси восстановлен! Новая ссылка:\n\n{link}\n\n"
            f"Лимит: {config.MAX_CONNECTIONS_PER_USER} подключений.",
        )
    except Exception:
        logger.warning("Could not notify user %d about restoration", target_tg_id)


# ── Callback: delete user ────────────────────────────────


@router.callback_query(F.data.startswith("admin:delete:"))
async def cb_delete(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await callback.answer(texts.ADMIN_USER_NOT_FOUND, show_alert=True)
        return

    await db.delete_user(user.id)
    await regenerate_proxy_config(db)
    await reload_proxy()

    await callback.answer(f"Пользователь {user.display_name} удалён", show_alert=True)

    await callback.message.edit_text(
        f"🗑 Пользователь {user.display_name} удалён.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 К списку", callback_data="admin:users:0")]
        ]),
    )


# ── Callback: noop (page counter button) ────────────────


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


# ── Helpers ──────────────────────────────────────────────


async def _show_user_info(callback: CallbackQuery, db: Database, tg_id: int) -> None:
    """Refresh user info card after action."""
    user = await db.get_user_by_telegram_id(tg_id)
    if not user:
        return

    created = _fmt_date(user.created_at)
    expires = _fmt_date(user.expires_at)

    if user.status == "active":
        status_line = "🟢 активен"
    elif user.status == "pending":
        status_line = "🔵 ожидает оплаты"
    elif user.status == "expired":
        status_line = "🟡 истёк"
    else:
        status_line = "🔴 заблокирован"

    text = (
        f"👤 {user.display_name}\n\n"
        f"Telegram ID: {user.telegram_id}\n"
        f"Статус: {status_line}\n"
        f"Создан: {created}\n"
        f"Подписка до: {expires}\n"
    )
    if user.revoked_at:
        text += f"Заблокирован: {_fmt_date(user.revoked_at)}\n"
        if user.revoke_reason:
            text += f"Причина: {user.revoke_reason}\n"

    keyboard = admin_user_detail(user.telegram_id, user.status)
    try:
        await callback.message.edit_text(text, reply_markup=keyboard)
    except Exception:
        pass
