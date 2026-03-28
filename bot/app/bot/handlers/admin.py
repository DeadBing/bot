import logging
import math

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from app import config
from app.db.database import Database
from app.proxy.secret_gen import generate_secret
from app.proxy.config_gen import regenerate_proxy_config
from app.proxy.reload import reload_proxy
from app.bot import texts
from app.bot.keyboards.inline import admin_user_actions, admin_users_pagination

logger = logging.getLogger(__name__)

router = Router(name="admin")

USERS_PER_PAGE = 20


def _is_admin(user_id: int) -> bool:
    return user_id in config.ADMIN_IDS


# ── Command handlers ─────────────────────────────────────


@router.message(Command("admin_users"))
async def cmd_admin_users(message: Message, db: Database) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NO_PERMISSION)
        return
    await _send_user_page(message, db, page=0)


@router.message(Command("admin_stats"))
async def cmd_admin_stats(message: Message, db: Database) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NO_PERMISSION)
        return

    total = await db.count_users()
    active = await db.count_users("active")
    revoked = await db.count_users("revoked")

    await message.answer(
        texts.ADMIN_STATS.format(total=total, active=active, revoked=revoked)
    )


@router.message(Command("admin_revoke"))
async def cmd_admin_revoke(message: Message, db: Database) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NO_PERMISSION)
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(texts.ADMIN_USAGE_REVOKE)
        return

    try:
        target_tg_id = int(args[1].strip())
    except ValueError:
        await message.answer(texts.ADMIN_USAGE_REVOKE)
        return

    await _revoke_user(message, db, target_tg_id)


@router.message(Command("admin_restore"))
async def cmd_admin_restore(message: Message, db: Database) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NO_PERMISSION)
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(texts.ADMIN_USAGE_RESTORE)
        return

    try:
        target_tg_id = int(args[1].strip())
    except ValueError:
        await message.answer(texts.ADMIN_USAGE_RESTORE)
        return

    await _restore_user(message, db, target_tg_id)


@router.message(Command("admin_delete"))
async def cmd_admin_delete(message: Message, db: Database) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer(texts.ADMIN_NO_PERMISSION)
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(texts.ADMIN_USAGE_DELETE)
        return

    try:
        target_tg_id = int(args[1].strip())
    except ValueError:
        await message.answer(texts.ADMIN_USAGE_DELETE)
        return

    await _delete_user(message, db, target_tg_id)


# ── Callback handlers ────────────────────────────────────


@router.callback_query(F.data.startswith("admin:page:"))
async def cb_admin_page(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    page = int(callback.data.split(":")[2])
    await _send_user_page(callback.message, db, page, edit=True)
    await callback.answer()


@router.callback_query(F.data.startswith("admin:revoke:"))
async def cb_admin_revoke(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    await _revoke_user(callback.message, db, target_tg_id)
    await callback.answer()


@router.callback_query(F.data.startswith("admin:restore:"))
async def cb_admin_restore(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    await _restore_user(callback.message, db, target_tg_id)
    await callback.answer()


@router.callback_query(F.data.startswith("admin:delete:"))
async def cb_admin_delete(callback: CallbackQuery, db: Database) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer(texts.ADMIN_NO_PERMISSION, show_alert=True)
        return

    target_tg_id = int(callback.data.split(":")[2])
    await _delete_user(callback.message, db, target_tg_id)
    await callback.answer()


# ── Helpers ──────────────────────────────────────────────


async def _send_user_page(
    message: Message, db: Database, page: int, edit: bool = False
) -> None:
    total = await db.count_users()
    total_pages = max(1, math.ceil(total / USERS_PER_PAGE))
    users = await db.get_all_users(limit=USERS_PER_PAGE, offset=page * USERS_PER_PAGE)

    text = texts.ADMIN_USERS_HEADER.format(total=total)
    for i, user in enumerate(users, start=page * USERS_PER_PAGE + 1):
        created = user.created_at[:10] if isinstance(user.created_at, str) else str(user.created_at)[:10]
        text += texts.ADMIN_USER_ROW.format(
            i=i,
            display_name=user.display_name,
            telegram_id=user.telegram_id,
            status=user.status,
            created_at=created,
        )

    keyboard = admin_users_pagination(page, total_pages)

    if edit:
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)


async def _revoke_user(message: Message, db: Database, target_tg_id: int) -> None:
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await message.answer(texts.ADMIN_USER_NOT_FOUND)
        return
    if user.status == "revoked":
        await message.answer(texts.ADMIN_USER_ALREADY_REVOKED)
        return

    await db.update_user_status(user.id, "revoked", reason="admin")
    await regenerate_proxy_config(db)
    await reload_proxy()

    await message.answer(
        texts.ADMIN_USER_REVOKED.format(
            display_name=user.display_name, telegram_id=user.telegram_id
        ),
        reply_markup=admin_user_actions(user.telegram_id, "revoked"),
    )

    # Notify the user
    try:
        await message.bot.send_message(
            target_tg_id,
            "Ваш прокси-ключ был отозван администратором.\n"
            "Обратитесь к администратору для восстановления.",
        )
    except Exception:
        logger.warning("Could not notify user %d about revocation", target_tg_id)


async def _restore_user(message: Message, db: Database, target_tg_id: int) -> None:
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await message.answer(texts.ADMIN_USER_NOT_FOUND)
        return
    if user.status not in ("revoked",):
        await message.answer(texts.ADMIN_USER_NOT_REVOKED)
        return

    new_secret = generate_secret()
    await db.reactivate_user(user.id, new_secret)
    await regenerate_proxy_config(db)
    await reload_proxy()

    await message.answer(
        texts.ADMIN_USER_RESTORED.format(
            display_name=user.display_name, telegram_id=user.telegram_id
        ),
        reply_markup=admin_user_actions(user.telegram_id, "active"),
    )

    # Notify the user with new link
    from app.proxy.link_gen import generate_proxy_link

    link = generate_proxy_link(
        config.SERVER_IP, config.PROXY_PORT, new_secret, config.TLS_DOMAIN
    )
    try:
        await message.bot.send_message(
            target_tg_id,
            f"Ваш прокси восстановлен! Новая ссылка:\n\n{link}\n\n"
            f"Лимит: {config.MAX_CONNECTIONS_PER_USER} подключений.",
        )
    except Exception:
        logger.warning("Could not notify user %d about restoration", target_tg_id)


async def _delete_user(message: Message, db: Database, target_tg_id: int) -> None:
    user = await db.get_user_by_telegram_id(target_tg_id)
    if not user:
        await message.answer(texts.ADMIN_USER_NOT_FOUND)
        return

    await db.delete_user(user.id)
    await regenerate_proxy_config(db)
    await reload_proxy()

    await message.answer(
        texts.ADMIN_USER_DELETED.format(
            display_name=user.display_name, telegram_id=user.telegram_id
        )
    )
