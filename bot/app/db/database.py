import aiosqlite
import logging
from typing import Optional
from datetime import datetime, timedelta

from app.db.models import User, AbuseEvent

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE NOT NULL,
    telegram_username TEXT,
    telegram_first_name TEXT,
    secret TEXT UNIQUE NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMP,
    revoke_reason TEXT,
    expires_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS abuse_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    connections_count INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id);
CREATE INDEX IF NOT EXISTS idx_users_status ON users(status);
CREATE INDEX IF NOT EXISTS idx_users_secret ON users(secret);
CREATE INDEX IF NOT EXISTS idx_abuse_events_user_id ON abuse_events(user_id);
"""

MIGRATIONS = [
    # Add expires_at column if missing (safe to re-run)
    "ALTER TABLE users ADD COLUMN expires_at TIMESTAMP",
]


def _row_to_user(row: aiosqlite.Row) -> User:
    return User(
        id=row[0],
        telegram_id=row[1],
        telegram_username=row[2],
        telegram_first_name=row[3],
        secret=row[4],
        status=row[5],
        created_at=row[6],
        updated_at=row[7],
        revoked_at=row[8],
        revoke_reason=row[9],
        expires_at=row[10] if len(row) > 10 else None,
    )


class Database:
    def __init__(self, db_path: str):
        self._db_path = db_path
        self._db: Optional[aiosqlite.Connection] = None

    async def initialize(self) -> None:
        self._db = await aiosqlite.connect(self._db_path)
        await self._db.execute("PRAGMA journal_mode=WAL")
        await self._db.execute("PRAGMA foreign_keys=ON")
        await self._db.executescript(SCHEMA)
        await self._db.commit()

        # Run migrations (ignore errors for already-applied ones)
        for migration in MIGRATIONS:
            try:
                await self._db.execute(migration)
                await self._db.commit()
            except Exception:
                pass  # Column already exists

        logger.info("Database initialized at %s", self._db_path)

    async def close(self) -> None:
        if self._db:
            await self._db.close()

    # ── User CRUD ────────────────────────────────────────────

    async def create_user(
        self,
        telegram_id: int,
        secret: str,
        days: int = 30,
        telegram_username: Optional[str] = None,
        telegram_first_name: Optional[str] = None,
    ) -> User:
        expires_at = (datetime.utcnow() + timedelta(days=days)).isoformat()
        cursor = await self._db.execute(
            """INSERT INTO users (telegram_id, telegram_username, telegram_first_name, secret, expires_at)
               VALUES (?, ?, ?, ?, ?)""",
            (telegram_id, telegram_username, telegram_first_name, secret, expires_at),
        )
        await self._db.commit()
        return await self.get_user_by_id(cursor.lastrowid)

    async def create_pending_user(
        self,
        telegram_id: int,
        secret: str,
        telegram_username: Optional[str] = None,
        telegram_first_name: Optional[str] = None,
    ) -> User:
        """Create a user with status 'pending' (awaiting payment). No expires_at yet."""
        cursor = await self._db.execute(
            """INSERT INTO users (telegram_id, telegram_username, telegram_first_name, secret, status)
               VALUES (?, ?, ?, ?, 'pending')""",
            (telegram_id, telegram_username, telegram_first_name, secret),
        )
        await self._db.commit()
        return await self.get_user_by_id(cursor.lastrowid)

    async def activate_user(self, user_id: int, days: int = 30) -> None:
        """Activate a pending user after payment."""
        now = datetime.utcnow().isoformat()
        expires_at = (datetime.utcnow() + timedelta(days=days)).isoformat()
        await self._db.execute(
            """UPDATE users SET status = 'active', expires_at = ?,
               revoked_at = NULL, revoke_reason = NULL, updated_at = ?
               WHERE id = ?""",
            (expires_at, now, user_id),
        )
        await self._db.commit()

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        async with self._db.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return _row_to_user(row) if row else None

    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        async with self._db.execute(
            "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return _row_to_user(row) if row else None

    async def get_user_by_proxy_name(self, proxy_name: str) -> Optional[User]:
        try:
            telegram_id = int(proxy_name.split("_", 1)[1])
        except (IndexError, ValueError):
            return None
        return await self.get_user_by_telegram_id(telegram_id)

    async def get_active_users(self) -> list[User]:
        async with self._db.execute(
            "SELECT * FROM users WHERE status = 'active' ORDER BY id"
        ) as cursor:
            rows = await cursor.fetchall()
            return [_row_to_user(r) for r in rows]

    async def get_all_users(self, limit: int = 50, offset: int = 0) -> list[User]:
        async with self._db.execute(
            "SELECT * FROM users WHERE status != 'deleted' ORDER BY id LIMIT ? OFFSET ?",
            (limit, offset),
        ) as cursor:
            rows = await cursor.fetchall()
            return [_row_to_user(r) for r in rows]

    async def count_users(self, status: Optional[str] = None) -> int:
        if status:
            async with self._db.execute(
                "SELECT COUNT(*) FROM users WHERE status = ?", (status,)
            ) as cursor:
                row = await cursor.fetchone()
                return row[0]
        else:
            async with self._db.execute(
                "SELECT COUNT(*) FROM users WHERE status != 'deleted'"
            ) as cursor:
                row = await cursor.fetchone()
                return row[0]

    async def update_user_status(
        self, user_id: int, status: str, reason: Optional[str] = None
    ) -> None:
        now = datetime.utcnow().isoformat()
        if status in ("revoked", "expired"):
            await self._db.execute(
                """UPDATE users SET status = ?, revoked_at = ?, revoke_reason = ?, updated_at = ?
                   WHERE id = ?""",
                (status, now, reason, now, user_id),
            )
        else:
            await self._db.execute(
                """UPDATE users SET status = ?, updated_at = ? WHERE id = ?""",
                (status, now, user_id),
            )
        await self._db.commit()

    async def reactivate_user(
        self, user_id: int, new_secret: str, days: int = 30
    ) -> None:
        now = datetime.utcnow().isoformat()
        expires_at = (datetime.utcnow() + timedelta(days=days)).isoformat()
        await self._db.execute(
            """UPDATE users SET status = 'active', secret = ?, revoked_at = NULL,
               revoke_reason = NULL, updated_at = ?, expires_at = ? WHERE id = ?""",
            (new_secret, now, expires_at, user_id),
        )
        await self._db.commit()

    async def set_subscription(self, user_id: int, days: int) -> None:
        """Set or extend subscription by N days from now."""
        now = datetime.utcnow().isoformat()
        expires_at = (datetime.utcnow() + timedelta(days=days)).isoformat()
        await self._db.execute(
            """UPDATE users SET expires_at = ?, updated_at = ? WHERE id = ?""",
            (expires_at, now, user_id),
        )
        await self._db.commit()

    async def get_expired_active_users(self) -> list[User]:
        """Get users whose status is 'active' but expires_at is in the past."""
        now = datetime.utcnow().isoformat()
        async with self._db.execute(
            """SELECT * FROM users
               WHERE status = 'active' AND expires_at IS NOT NULL AND expires_at < ?""",
            (now,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [_row_to_user(r) for r in rows]

    async def delete_user(self, user_id: int) -> None:
        await self.update_user_status(user_id, "deleted", reason="admin")

    # ── Abuse events ─────────────────────────────────────────

    async def record_abuse_event(self, user_id: int, connections_count: int) -> None:
        await self._db.execute(
            "INSERT INTO abuse_events (user_id, connections_count) VALUES (?, ?)",
            (user_id, connections_count),
        )
        await self._db.commit()

    async def get_abuse_events(
        self, user_id: int, limit: int = 10
    ) -> list[AbuseEvent]:
        async with self._db.execute(
            """SELECT * FROM abuse_events WHERE user_id = ?
               ORDER BY created_at DESC LIMIT ?""",
            (user_id, limit),
        ) as cursor:
            rows = await cursor.fetchall()
            return [
                AbuseEvent(id=r[0], user_id=r[1], connections_count=r[2], created_at=r[3])
                for r in rows
            ]
