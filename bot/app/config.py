import os


BOT_TOKEN: str = os.environ["BOT_TOKEN"]
ADMIN_IDS: list[int] = [int(x.strip()) for x in os.environ["ADMIN_IDS"].split(",")]
SERVER_IP: str = os.environ["SERVER_IP"]
PROXY_PORT: int = int(os.environ.get("PROXY_PORT", "2443"))
TLS_DOMAIN: str = os.environ.get("TLS_DOMAIN", "ajax.aspnetcdn.com")
MAX_CONNECTIONS_PER_USER: int = int(os.environ.get("MAX_CONNECTIONS_PER_USER", "5"))
MONITOR_INTERVAL: int = int(os.environ.get("MONITOR_INTERVAL", "60"))

SUBSCRIPTION_PRICE_STARS: int = int(os.environ.get("SUBSCRIPTION_PRICE_STARS", "50"))

PROXY_CONFIG_PATH: str = os.environ.get("PROXY_CONFIG_PATH", "/app/proxy-config/config.py")
PROXY_CONTAINER_NAME: str = os.environ.get("PROXY_CONTAINER_NAME", "mtproxy")
DB_PATH: str = os.environ.get("DB_PATH", "/app/data/bot.db")
