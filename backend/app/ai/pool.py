import hashlib
import json
import time
from typing import Any, Dict, Optional

from .config import TASK_REGISTRY
from .providers import AIProvider, RateLimitError
from .tracker import UsageTracker


MODEL_PRICING_PER_MTOK: Dict[str, float] = {
    "gemini-3.6-flash": 0.0000025,
    "gemini-2.5-flash": 0.00000125,
    "llama-3.1-8b-instant": 0.0006,
    "google/gemini-2.5-flash": 0.00000125,
    "@cf/aiproxy/gemini-2.5-flash": 0.00000125,
}


def estimate_cost(model: Optional[str], tokens: int) -> float:
    if not model or tokens <= 0:
        return 0.0
    per_mtok = MODEL_PRICING_PER_MTOK.get(model)
    if per_mtok is None:
        return 0.0
    return max(0.0, (tokens / 1000.0) * per_mtok)


def estimate_tokens(prompt: str) -> int:
    return max(0, len(prompt) // 4)


class ProviderPool:
    def __init__(self, providers: Optional[list] = None, tracker: Optional[UsageTracker] = None):
        self.providers: list = sorted(providers or [], key=lambda p: p.priority)
        self.tracker: UsageTracker = tracker or UsageTracker()

    def execute(self, task_name: str, request: Optional[dict] = None) -> Any:
        if task_name not in TASK_REGISTRY:
            raise KeyError(f"unknown task: {task_name}")
        task = TASK_REGISTRY[task_name]
        request = request or {}
        key = self._cache_key(task_name, request)
        cached = self.tracker.get_cache(key)
        if cached is not None:
            return cached

        candidates = [
            provider
            for provider in self.providers
            if provider.supports_task(task_name)
            and provider.is_available()
            and not self.tracker.is_on_cooldown(provider.name)
        ]

        for provider in candidates:
            start = time.perf_counter()
            try:
                if task.required_capabilities & {"image"}:
                    result, usage = provider.generate_image(
                        request.get("prompt", ""), request.get("size")
                    )
                else:
                    result, usage = provider.generate_text(request.get("prompt", ""))
            except Exception as exc:
                duration_ms = (time.perf_counter() - start) * 1000
                rate_limited = isinstance(exc, RateLimitError)
                self.tracker.record(
                    provider.name,
                    task_name,
                    duration_ms,
                    success=False,
                    error=str(exc),
                    rate_limited=rate_limited,
                )
                if rate_limited:
                    self.tracker.set_cooldown(provider.name, exc.retry_after)
                continue

            duration_ms = (time.perf_counter() - start) * 1000
            usage = usage or {}
            tokens = int(usage.get("tokens") or 0)
            if not tokens:
                tokens = estimate_tokens(request.get("prompt", ""))
            cost = estimate_cost(getattr(provider, "model", None), tokens)
            self.tracker.record(
                provider.name,
                task_name,
                duration_ms,
                success=True,
                tokens=tokens,
                cost=cost,
            )
            self.tracker.put_cache(key, result)
            return result

        return None

    def _cache_key(self, task_name: str, request: dict) -> str:
        payload = {"task": task_name, "request": request}
        raw = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def provider_status(self) -> list:
        status = []
        for config in self.providers:
            available = config.is_available() and not self.tracker.is_on_cooldown(config.name)
            status.append(
                {
                    "name": config.name,
                    "priority": config.priority,
                    "capabilities": sorted(config.capabilities),
                    "available": available,
                }
            )
        return status


_pool: Optional[ProviderPool] = None


def get_pool() -> ProviderPool:
    global _pool
    if _pool is None:
        from .config import resolve_providers
        from .providers import create_providers

        tracker = UsageTracker()
        _pool = ProviderPool(providers=create_providers(resolve_providers()), tracker=tracker)
    return _pool
