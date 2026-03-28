WELCOME = (
    "Добро пожаловать! Ваш персональный прокси готов.\n\n"
    "Нажмите на ссылку для подключения:\n"
    "{link}\n\n"
    "Подписка до: {expires}\n"
    "Лимит: {max_conns} одновременных подключений.\n"
    "Не передавайте ссылку третьим лицам."
)

ALREADY_ACTIVE = (
    "У вас уже есть активный прокси:\n\n"
    "{link}\n\n"
    "Подписка до: {expires}\n"
    "Если возникли проблемы — обратитесь к администратору."
)

REVOKED_MESSAGE = (
    "Ваш прокси был отозван.\n"
    "Обратитесь к администратору для восстановления."
)

EXPIRED_MESSAGE = (
    "Срок вашей подписки истёк.\n"
    "Обратитесь к администратору для продления."
)

DELETED_WELCOME_BACK = (
    "С возвращением! Вам выдан новый прокси-ключ.\n\n"
    "Нажмите на ссылку для подключения:\n"
    "{link}\n\n"
    "Подписка до: {expires}\n"
    "Лимит: {max_conns} одновременных подключений.\n"
    "Не передавайте ссылку третьим лицам."
)

MY_PROXY = (
    "Ваш прокси:\n\n"
    "{link}\n\n"
    "Статус: {status}\n"
    "Подписка до: {expires}"
)

MY_PROXY_NO_KEY = "У вас пока нет прокси-ключа. Нажмите /start для получения."

STATUS_ACTIVE = "активен"
STATUS_REVOKED = "отозван"
STATUS_EXPIRED = "истёк"

STATUS_INFO = (
    "📊 Ваш статус:\n\n"
    "Состояние: {status}\n"
    "Зарегистрирован: {created_at}\n"
    "Подписка до: {expires_at}"
)

HELP = (
    "Используйте кнопки внизу экрана:\n\n"
    "🔑 Мой прокси — показать ссылку\n"
    "📊 Статус — информация об аккаунте\n"
    "❓ Помощь — эта справка"
)

# ── Admin texts ──────────────────────────────────────────

ADMIN_NO_PERMISSION = "У вас нет прав администратора."

ADMIN_USERS_HEADER = "Пользователи ({total}):\n\n"

ADMIN_USER_ROW = (
    "{i}. {display_name} (ID: {telegram_id})\n"
    "   Статус: {status} | Создан: {created_at}\n"
)

ADMIN_STATS = (
    "📊 Статистика:\n\n"
    "Всего пользователей: {total}\n"
    "Активных: {active}\n"
    "Заблокированных: {revoked}\n"
    "Истёкших: {expired}\n"
)

ADMIN_USER_REVOKED = "Пользователь {display_name} (ID: {telegram_id}) заблокирован."
ADMIN_USER_RESTORED = (
    "Пользователь {display_name} (ID: {telegram_id}) восстановлен с новым ключом."
)
ADMIN_USER_DELETED = "Пользователь {display_name} (ID: {telegram_id}) удалён."
ADMIN_USER_NOT_FOUND = "Пользователь не найден."
ADMIN_USER_ALREADY_REVOKED = "Пользователь уже заблокирован."
ADMIN_USER_NOT_REVOKED = "Пользователь не заблокирован."
ADMIN_TRIAL_GRANTED = "Пробная подписка на 3 дня выдана пользователю {display_name}."
