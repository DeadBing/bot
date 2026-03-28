from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    id: int
    telegram_id: int
    telegram_username: Optional[str]
    telegram_first_name: Optional[str]
    secret: str
    status: str  # active / revoked / deleted
    created_at: datetime
    updated_at: datetime
    revoked_at: Optional[datetime]
    revoke_reason: Optional[str]

    @property
    def proxy_name(self) -> str:
        return f"u_{self.telegram_id}"

    @property
    def display_name(self) -> str:
        if self.telegram_username:
            return f"@{self.telegram_username}"
        if self.telegram_first_name:
            return self.telegram_first_name
        return str(self.telegram_id)


@dataclass
class AbuseEvent:
    id: int
    user_id: int
    connections_count: int
    created_at: datetime
