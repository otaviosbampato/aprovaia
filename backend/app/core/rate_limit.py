import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from app.core.errors import ApiError

_MAX_KEYS = 10_000


class RateLimiter:
    """Janela deslizante em memória. Vale por processo: suficiente para uma única instância."""

    def __init__(
        self, limit: int, window_seconds: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = self._clock()
        cutoff = now - self.window_seconds
        with self._lock:
            if len(self._hits) > _MAX_KEYS:
                self._prune(cutoff)
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            return True

    def _prune(self, cutoff: float) -> None:
        for key in [k for k, hits in self._hits.items() if not hits or hits[-1] <= cutoff]:
            del self._hits[key]


@dataclass
class RateLimits:
    enabled: bool
    login_by_email: RateLimiter
    login_by_ip: RateLimiter
    register_by_ip: RateLimiter
    email_by_ip: RateLimiter
    email_by_address: RateLimiter
    password_check_by_user: RateLimiter
    grading_hour_by_user: RateLimiter
    grading_day_by_user: RateLimiter

    def enforce(self, limiter: RateLimiter, key: str) -> None:
        if self.enabled and not limiter.allow(key):
            raise ApiError(
                429,
                "rate_limited",
                "Muitas tentativas. Aguarde alguns minutos e tente novamente.",
                headers={"Retry-After": str(limiter.window_seconds)},
            )


def build_rate_limits(enabled: bool, grading_per_hour: int = 5, grading_per_day: int = 20) -> RateLimits:
    return RateLimits(
        enabled=enabled,
        login_by_email=RateLimiter(5, 15 * 60),
        login_by_ip=RateLimiter(30, 15 * 60),
        register_by_ip=RateLimiter(10, 60 * 60),
        email_by_ip=RateLimiter(10, 60 * 60),
        email_by_address=RateLimiter(3, 60 * 60),
        password_check_by_user=RateLimiter(5, 15 * 60),
        grading_hour_by_user=RateLimiter(grading_per_hour, 60 * 60),
        grading_day_by_user=RateLimiter(grading_per_day, 24 * 60 * 60),
    )


class InFlightGuard:
    """Impede duas correções simultâneas do mesmo usuário (controle de custo)."""

    def __init__(self) -> None:
        self._active: set[str] = set()
        self._lock = threading.Lock()

    def acquire(self, key: str) -> bool:
        with self._lock:
            if key in self._active:
                return False
            self._active.add(key)
            return True

    def release(self, key: str) -> None:
        with self._lock:
            self._active.discard(key)
