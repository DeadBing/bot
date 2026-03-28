import logging
from typing import TYPE_CHECKING

from app import config

if TYPE_CHECKING:
    from app.db.database import Database

logger = logging.getLogger(__name__)


async def regenerate_proxy_config(db: "Database") -> None:
    """Generate mtprotoproxy config.py from active users in the database."""
    active_users = await db.get_active_users()

    users_dict: dict[str, str] = {}
    max_tcp: dict[str, int] = {}

    for user in active_users:
        name = user.proxy_name
        users_dict[name] = user.secret
        max_tcp[name] = config.MAX_CONNECTIONS_PER_USER

    config_content = (
        f"PORT = {config.PROXY_PORT}\n"
        f"\n"
        f"USERS = {repr(users_dict)}\n"
        f"\n"
        f'MODES = {{"classic": False, "secure": False, "tls": True}}\n'
        f"\n"
        f'TLS_DOMAIN = "{config.TLS_DOMAIN}"\n'
        f"\n"
        f"USER_MAX_TCP_CONNS = {repr(max_tcp)}\n"
    )

    with open(config.PROXY_CONFIG_PATH, "w") as f:
        f.write(config_content)

    logger.info(
        "Proxy config regenerated: %d active users", len(active_users)
    )
