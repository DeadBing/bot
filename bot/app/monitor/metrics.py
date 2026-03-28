import asyncio
import logging
import re
import shutil

logger = logging.getLogger(__name__)

_ss_warned = False


async def get_connections_via_ss(proxy_port: int) -> dict[str, int]:
    """Count established TCP connections to the proxy port using ss."""
    global _ss_warned
    if not shutil.which("ss"):
        if not _ss_warned:
            logger.warning("ss not found, skipping connection counting via ss")
            _ss_warned = True
        return {}

    try:
        proc = await asyncio.create_subprocess_exec(
            "ss", "-tn", "state", "established",
            f"sport = :{proxy_port}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            return {}

        lines = stdout.decode().strip().split("\n")
        count = max(0, len(lines) - 1)
        return {"_total": count}
    except Exception:
        return {}


async def get_connections_via_docker_logs(
    container_name: str,
) -> dict[str, int]:
    """Parse recent mtprotoproxy docker logs for per-user connection info."""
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
            # alexbers/mtprotoproxy logs: "u_12345 connected from 1.2.3.4"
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


async def get_user_connection_counts(
    proxy_port: int, container_name: str
) -> dict[str, int]:
    """Get per-user connection counts. Tries docker logs first, then ss."""
    per_user = await get_connections_via_docker_logs(container_name)
    if per_user:
        return per_user

    return await get_connections_via_ss(proxy_port)
