from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from app.core.config import settings


class LoginRateLimiter:
    def __init__(self, max_attempts: int | None = None, window_seconds: int | None = None) -> None:
        self.max_attempts = max_attempts if max_attempts is not None else settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS
        self.window_seconds = (
            window_seconds if window_seconds is not None else settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        )
        self._by_username: dict[str, deque[datetime]] = defaultdict(deque)
        self._by_ip: dict[str, deque[datetime]] = defaultdict(deque)

    def _prune(self, bucket: deque[datetime], now: datetime) -> None:
        cutoff = now - timedelta(seconds=self.window_seconds)
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def is_locked(self, username: str, client_ip: str | None) -> bool:
        now = datetime.now(timezone.utc)
        u_key = username.strip().lower()
        u_bucket = self._by_username[u_key]
        self._prune(u_bucket, now)
        if len(u_bucket) >= self.max_attempts:
            return True

        if client_ip:
            ip_bucket = self._by_ip[client_ip]
            self._prune(ip_bucket, now)
            if len(ip_bucket) >= self.max_attempts:
                return True

        return False

    def record_failure(self, username: str, client_ip: str | None) -> None:
        now = datetime.now(timezone.utc)
        u_key = username.strip().lower()
        u_bucket = self._by_username[u_key]
        self._prune(u_bucket, now)
        u_bucket.append(now)

        if client_ip:
            ip_bucket = self._by_ip[client_ip]
            self._prune(ip_bucket, now)
            ip_bucket.append(now)

    def clear(self, username: str, client_ip: str | None = None) -> None:
        self._by_username.pop(username.strip().lower(), None)
        if client_ip:
            self._by_ip.pop(client_ip, None)


login_rate_limiter = LoginRateLimiter()
