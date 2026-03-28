WELCOME = (
    "Добро пожаловать! Ваш персональный прокси готов.\n\n"
    "Нажмите на ссылку для подключения:\n"
    "{link}\n\n"
    "Лимит: {max_conns} одновременных подключений.\n"
    "Не передавайте ссылку третьим лицам."
)

ALREADY_ACTIVE = (
    "У вас уже есть активный прокси:\n\n"
    "{link}\n\n"
    "Если возникли проблемы — обратитесь к администратору."
)

REVOKED_MESSAGE = (
    "Ваш прокси был отозван.\n"
    "Обратитесь к администратору для восстановления."
)

DELETED_WELCOME_BACK = (
    "С возвращением! Вам выдан новый прокси-ключ.\n\n"
    "Нажмите на ссылку для подключения:\n"
    "{link}\n\n"
    "Лимит: {max_conns} одновременных подключений.\n"
    "Не передавайте ссылку третьим лицам."
)

MY_PROXY = (
    "Ваш прокси:\n\n"
    "{link}\n\n"
    "Статус: {status}"
)

MY_PROXY_NO_KEY = "У вас пока нет прокси-ключа. Нажмите /start для получения."

STATUS_ACTIVE = "активен"
STATUS_REVOKED = "отозван"

HELP = (
    "Доступные команды:\n\n"
    "/start — Получить прокси\n"
    "/myproxy — Показать ссылку\n"
    "/help — Помощь"
)

# ── Admin texts ──────────────────────────────────────────

ADMIN_NO_PERMISSION = "У вас нет прав администратора."

ADMIN_USERS_HEADER = "Пользователи ({total}):\n\n"

ADMIN_USER_ROW = (
    "{i}. {display_name} (ID: {telegram_id})\n"
    "   Статус: {status} | Создан: {created_at}\n"
)

ADMIN_STATS = (
    "Статистика:\n\n"
    "Всего пользователей: {total}\n"
    "Активных: {active}\n"
    "Заблокированных: {revoked}\n"
)

ADMIN_USER_REVOKED = "Пользователь {display_name} (ID: {telegram_id}) заблокирован."
ADMIN_USER_RESTORED = (
    "Пользователь {display_name} (ID: {telegram_id}) восстановлен с новым ключом."
)
ADMIN_USER_DELETED = "Пользователь {display_name} (ID: {telegram_id}) удалён."
ADMIN_USER_NOT_FOUND = "Пользователь не найден."
ADMIN_USER_ALREADY_REVOKED = "Пользователь уже заблокирован."
ADMIN_USER_NOT_REVOKED = "Пользователь не заблокирован."

ADMIN_USAGE_REVOKE = "Использование: /admin_revoke <telegram_id>"
ADMIN_USAGE_RESTORE = "Использование: /admin_restore <telegram_id>"
ADMIN_USAGE_DELETE = "Использование: /admin_delete <telegram_id>"
