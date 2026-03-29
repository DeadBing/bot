import asyncio
import logging
import re

logger = logging.getLogger(__name__)


async def get_user_connection_counts(
    proxy_port: int, container_name: str
) -> dict[str, int]:
    """Get per-user connection counts by parsing mtproxy docker logs."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "docker", "logs", "--tail", "500", container_name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        output = stderr.decode() + stdout.decode()
        user_connections: dict[str, int] = {}

        for line in output.split("\n"):
            conn_match = re.search(r"(u_\d+)\s+(connected|disconnected)", line)
            if conn_match:
                user = conn_match.group(1)
                action = conn_match.group(2)
                if action == "connected":
                    user_connections[user] = user_connections.get(user, 0) + 1
                elif action == "disconnected":
                    user_connections[user] = max(0, user_connections.get(user, 0) - 1)

        return user_connections
    except Exception:
        logger.exception("Error parsing docker logs")
        return {}
