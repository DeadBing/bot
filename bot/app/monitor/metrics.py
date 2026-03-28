import asyncio
import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# mtprotoproxy exposes stats at its stats port.
# We parse the output to get per-user connection counts.
# If the proxy doesn't expose per-user metrics natively,
# we fall back to parsing `ss` output to count connections to the proxy port.


async def get_connections_via_ss(proxy_port: int) -> dict[str, int]:
    """Count established TCP connections to the proxy port using ss.

    Returns a dict mapping remote IP:port pairs, but since we can't
    determine which secret a connection uses from ss alone, this
    returns total connection count as {"_total": count}.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            "ss", "-tn", "state", "established",
            f"sport = :{proxy_port}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            logger.warning("ss command failed: %s", stderr.decode().strip())
            return {}

        lines = stdout.decode().strip().split("\n")
        # Skip header line
        count = max(0, len(lines) - 1)
        return {"_total": count}
    except Exception:
        logger.exception("Error running ss")
        return {}


async def get_connections_via_docker_logs(
    container_name: str,
) -> dict[str, int]:
    """Parse recent mtprotoproxy docker logs for per-user connection info.

    mtprotoproxy logs connections like:
      user u_123456 connected (N connections)

    Returns dict mapping proxy_name -> current connection count.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            "docker", "logs", "--tail", "200", container_name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        # mtprotoproxy writes to stderr
        output = stderr.decode() + stdout.decode()

        # Track connections by parsing log output
        # This is a best-effort approach; real counts come from USER_MAX_TCP_CONNS
        user_connections: dict[str, int] = {}

        # Pattern for connection events (varies by mtprotoproxy version)
        for line in output.split("\n"):
            # Look for patterns like "user1 connected" / "user1 disconnected"
            conn_match = re.search(r"(\w+) (connected|disconnected)", line)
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


async def get_user_connection_counts(
    proxy_port: int, container_name: str
) -> dict[str, int]:
    """Get per-user connection counts using available methods.

    Tries docker logs first (per-user data), falls back to ss (total only).
    """
    # Try docker logs for per-user info
    per_user = await get_connections_via_docker_logs(container_name)
    if per_user:
        return per_user

    # Fallback: total connections via ss
    return await get_connections_via_ss(proxy_port)
