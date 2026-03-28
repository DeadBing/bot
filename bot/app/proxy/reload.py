import asyncio
import logging

from app import config

logger = logging.getLogger(__name__)


async def reload_proxy() -> bool:
    """Send SIGUSR2 to the mtprotoproxy container to reload config.

    Returns True on success, False on failure.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            "docker", "kill", f"--signal=SIGUSR2", config.PROXY_CONTAINER_NAME,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode == 0:
            logger.info("Proxy config reload signal sent successfully")
            return True
        else:
            logger.error(
                "Failed to send reload signal: %s",
                stderr.decode().strip(),
            )
            return False
    except Exception:
        logger.exception("Error sending reload signal to proxy")
        return False
