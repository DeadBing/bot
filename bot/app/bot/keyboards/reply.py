from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from app import config


BTN_MY_PROXY = "🔑 Мой прокси"
BTN_STATUS = "📊 Статус"
BTN_HELP = "❓ Помощь"
BTN_ADMIN = "⚙️ Админ-панель"


def user_menu(telegram_id: int) -> ReplyKeyboardMarkup:
    """Main reply keyboard. Admins get an extra button."""
    rows = [
        [KeyboardButton(text=BTN_MY_PROXY), KeyboardButton(text=BTN_STATUS)],
        [KeyboardButton(text=BTN_HELP)],
    ]
    if telegram_id in config.ADMIN_IDS:
        rows[1].append(KeyboardButton(text=BTN_ADMIN))

    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
