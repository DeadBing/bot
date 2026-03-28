from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def admin_user_actions(telegram_id: int, status: str) -> InlineKeyboardMarkup:
    """Inline keyboard with admin actions for a specific user."""
    buttons = []
    if status == "active":
        buttons.append(
            InlineKeyboardButton(
                text="Заблокировать",
                callback_data=f"admin:revoke:{telegram_id}",
            )
        )
    elif status == "revoked":
        buttons.append(
            InlineKeyboardButton(
                text="Восстановить",
                callback_data=f"admin:restore:{telegram_id}",
            )
        )
    buttons.append(
        InlineKeyboardButton(
            text="Удалить",
            callback_data=f"admin:delete:{telegram_id}",
        )
    )
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def admin_users_pagination(page: int, total_pages: int) -> InlineKeyboardMarkup:
    """Pagination keyboard for user list."""
    buttons = []
    if page > 0:
        buttons.append(
            InlineKeyboardButton(text="< Назад", callback_data=f"admin:page:{page - 1}")
        )
    if page < total_pages - 1:
        buttons.append(
            InlineKeyboardButton(text="Вперёд >", callback_data=f"admin:page:{page + 1}")
        )
    if not buttons:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[buttons])
