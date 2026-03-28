from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


# ── Admin panel ──────────────────────────────────────────

def admin_panel() -> InlineKeyboardMarkup:
    """Main admin panel keyboard."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👥 Пользователи", callback_data="admin:users:0"),
            InlineKeyboardButton(text="📊 Статистика", callback_data="admin:stats"),
        ],
    ])


# ── User list with per-user actions ─────────────────────

def _format_exp(user) -> str:
    if not user.expires_at:
        return "∞"
    s = user.expires_at if isinstance(user.expires_at, str) else str(user.expires_at)
    return s[5:10]  # MM-DD


def admin_user_list(
    users: list, page: int, total_pages: int
) -> InlineKeyboardMarkup:
    """User list with action button per user + pagination."""
    rows = []
    for user in users:
        if user.status == "active":
            emoji = "🟢"
        elif user.status == "pending":
            emoji = "🔵"
        elif user.status == "expired":
            emoji = "🟡"
        else:
            emoji = "🔴"

        exp = _format_exp(user)
        label = f"{emoji} {user.display_name} [{exp}]"

        if user.status == "active":
            action = InlineKeyboardButton(
                text="❌", callback_data=f"admin:revoke:{user.telegram_id}"
            )
        elif user.status == "pending":
            action = InlineKeyboardButton(
                text="🎁", callback_data=f"admin:trial:{user.telegram_id}"
            )
        else:
            action = InlineKeyboardButton(
                text="✅", callback_data=f"admin:restore:{user.telegram_id}"
            )

        rows.append([
            InlineKeyboardButton(text=label, callback_data=f"admin:info:{user.telegram_id}"),
            action,
        ])

    # Pagination row
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"admin:users:{page - 1}"))
    nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"admin:users:{page + 1}"))
    rows.append(nav)

    # Back to panel
    rows.append([InlineKeyboardButton(text="🔙 Назад в панель", callback_data="admin:panel")])

    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── Single user detail ───────────────────────────────────

def admin_user_detail(telegram_id: int, status: str) -> InlineKeyboardMarkup:
    """Detail view for a single user with actions."""
    rows = []

    # Subscription management
    rows.append([
        InlineKeyboardButton(
            text="🕐 Пробная (3 дня)", callback_data=f"admin:trial:{telegram_id}"
        ),
        InlineKeyboardButton(
            text="📅 +30 дней", callback_data=f"admin:extend:{telegram_id}"
        ),
    ])

    if status == "active":
        rows.append([
            InlineKeyboardButton(
                text="❌ Заблокировать", callback_data=f"admin:revoke:{telegram_id}"
            ),
        ])
    elif status in ("revoked", "expired", "pending"):
        rows.append([
            InlineKeyboardButton(
                text="✅ Восстановить (30 дней)", callback_data=f"admin:restore:{telegram_id}"
            ),
        ])

    rows.append([
        InlineKeyboardButton(
            text="🗑 Удалить", callback_data=f"admin:delete:{telegram_id}"
        ),
    ])
    rows.append([
        InlineKeyboardButton(text="🔙 К списку", callback_data="admin:users:0"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)
