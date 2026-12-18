import time
from typing import Any, Dict, Optional, Tuple


DEFAULT_CACHE_TTL = 300


class UsageRecord:
    def __init__(
        self,
        provider: str,
        task: str,
        success: bool,
        duration_ms: float,
        tokens: int = 0,
        cost: float = 0.0,
        error: Optional[str] = None,
        rate_limited: bool = False,
    ):
        self.provider = provider
        self.task = task
        self.success = success
        self.duration_ms = duration_ms
        self.tokens = tokens
        self.cost = cost
        self.error = error
        self.rate_limited = rate_limited

    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.provider,
            "task": self.task,
            "success": self.success,
            "duration_ms": round(self.duration_ms, 3),
            "tokens": self.tokens,
            "cost": round(self.cost, 6),
            "error": self.error,
            "rate_limited": self.rate_limited,
        }


class UsageTracker:
    def __init__(self, cache_ttl: float = DEFAULT_CACHE_TTL):
        self.records: list = []
        self.cooldowns: Dict[str, float] = {}
        self._cache: Dict[str, Tuple[Any, float]] = {}
        self.cache_ttl = cache_ttl

    def set_cooldown(self, provider: str, seconds: float) -> None:
        self.cooldowns[provider] = time.monotonic() + max(0.0, seconds)

    def clear_cooldown(self, provider: str) -> None:
        self.cooldowns.pop(provider, None)

    def is_on_cooldown(self, provider: str) -> bool:
        expiry = self.cooldowns.get(provider)
        if expiry is None:
            return False
        if time.monotonic() >= expiry:
            self.clear_cooldown(provider)
            return False
        return True

    def record(
        self,
        provider: str,
        task: str,
        duration_ms: float,
        success: bool,
        tokens: int = 0,
        cost: float = 0.0,
        error: Optional[str] = None,
        rate_limited: bool = False,
    ) -> UsageRecord:
        record = UsageRecord(
            provider=provider,
            task=task,
            success=success,
            duration_ms=duration_ms,
            tokens=tokens,
            cost=cost,
            error=error,
            rate_limited=rate_limited,
        )
        self.records.append(record)
        return record

    def get_cache(self, key: str) -> Any:
        entry = self._cache.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if time.monotonic() >= expires_at:
            self._cache.pop(key, None)
            return None
        return value

    def put_cache(self, key: str, value: Any) -> None:
        self._cache[key] = (value, time.monotonic() + self.cache_ttl)

    def stats(self) -> Dict[str, Any]:
        total_requests = len(self.records)
        total_failures = sum(1 for r in self.records if not r.success)
        total_rate_limits = sum(1 for r in self.records if r.rate_limited)
        total_tokens = sum(r.tokens for r in self.records)
        total_cost = round(sum(r.cost for r in self.records), 6)
        per_provider: Dict[str, Dict[str, Any]] = {}
        for record in self.records:
            entry = per_provider.setdefault(
                record.provider,
                {"requests": 0, "failures": 0, "rate_limits": 0, "tokens": 0, "cost": 0.0},
            )
            entry["requests"] += 1
            if not record.success:
                entry["failures"] += 1
            if record.rate_limited:
                entry["rate_limits"] += 1
            entry["tokens"] += record.tokens
            entry["cost"] = round(entry["cost"] + record.cost, 6)
        return {
            "total_requests": total_requests,
            "total_failures": total_failures,
            "total_rate_limits": total_rate_limits,
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "per_provider": per_provider,
        }

    def reset(self) -> None:
        self.records = []
        self.cooldowns.clear()
        self._cache.clear()
