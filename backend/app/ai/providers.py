import base64
from typing import Any, Dict, Optional, Tuple

import requests

from .config import TASK_REGISTRY


class ProviderError(Exception):
    pass


class ProviderUnavailable(ProviderError):
    pass


class RateLimitError(ProviderError):
    def __init__(self, retry_after: float = 60.0):
        self.retry_after = retry_after
        super().__init__("provider rate limit exceeded")


RATE_LIMIT_MARKERS = ("rate limit", "rate_limit", "too many requests", "quota exceeded")
DEFAULT_TIMEOUT = 30


def _is_rate_limit_response(resp: requests.Response) -> bool:
    if resp.status_code == 429:
        return True
    try:
        text = resp.text[:200].lower()
    except Exception:
        return False
    return any(marker in text for marker in RATE_LIMIT_MARKERS)


def _post(url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> requests.Response:
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=DEFAULT_TIMEOUT)
    except requests.RequestException as exc:
        raise ProviderUnavailable(str(exc)) from exc
    if _is_rate_limit_response(resp):
        retry_after: Any = None
        if resp.headers is not None:
            retry_after = resp.headers.get("retry-after")
        try:
            retry_after = float(retry_after)
        except (TypeError, ValueError):
            retry_after = 60.0
        raise RateLimitError(retry_after)
    if resp.status_code >= 500:
        raise ProviderUnavailable(f"HTTP {resp.status_code}")
    if resp.status_code != 200:
        raise ProviderUnavailable(f"HTTP {resp.status_code}: {resp.text[:200]}")
    return resp


def extract_image_payload(data: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(data, dict):
        return None
    output = data.get("output")
    if not isinstance(output, dict):
        return None
    images = output.get("images")
    if images is None and isinstance(output.get("image"), (dict, str)):
        images = [output]
    if not images:
        return None
    for img in images:
        if not isinstance(img, dict) or img.get("image") is None:
            continue
        raw = img["image"]
        if isinstance(raw, str) and raw.startswith("data:"):
            mime, _, b64 = raw.partition(",")
            try:
                return {"bytes": base64.b64decode(b64), "mime_type": mime or "image/png"}
            except Exception:
                continue
        if isinstance(raw, dict):
            mime = raw.get("mimeType") or "image/png"
            try:
                return {"bytes": base64.b64decode(raw.get("data", "")), "mime_type": mime}
            except Exception:
                continue
    return None


class AIProvider:
    name: str = ""
    priority: int = 0
    capabilities: frozenset = frozenset()
    api_key: Optional[str] = None
    model: Optional[str] = None

    def supports_task(self, task_name: str) -> bool:
        task = TASK_REGISTRY.get(task_name)
        if task is None:
            return False
        return task.required_capabilities.issubset(self.capabilities)

    def is_available(self) -> bool:
        return bool(self.api_key)

    def generate_text(self, prompt: str) -> Tuple[str, Optional[Dict[str, int]]]:
        raise NotImplementedError

    def generate_image(self, prompt: str, size: Optional[str] = None) -> Tuple[Any, Optional[Dict[str, int]]]:
        raise NotImplementedError


class GeminiProvider(AIProvider):
    name = "gemini"
    priority = 10
    capabilities = frozenset({"text", "vision", "image"})

    def __init__(self, api_key: str, model: Optional[str]):
        self.api_key = api_key
        self.model = model

    def generate_text(self, prompt: str) -> Tuple[str, Optional[Dict[str, int]]]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        resp = _post(
            url,
            {"x-goog-api-key": self.api_key},
            {"contents": [{"parts": [{"text": prompt}]}]},
        )
        data = resp.json()
        text_parts: list = []
        for candidate in data.get("candidates") or []:
            for part in (candidate.get("content") or {}).get("parts") or []:
                if part.get("text"):
                    text_parts.append(part["text"])
        text = "".join(text_parts).strip()
        if not text:
            raise ProviderUnavailable("gemini returned an empty text response")
        usage = data.get("usageMetadata") or {}
        return text, {"tokens": int(usage.get("totalTokenCount") or 0)}

    def generate_image(self, prompt: str, size: Optional[str] = None) -> Tuple[Any, Optional[Dict[str, int]]]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateImage"
        payload: Dict[str, Any] = {"prompt": prompt}
        if size:
            payload["imageConfig"] = {"aspect_ratio": size}
        resp = _post(url, {"x-goog-api-key": self.api_key}, payload)
        data = resp.json()
        image = extract_image_payload(data)
        if image is None:
            raise ProviderUnavailable("gemini returned no image payload")
        return image, {"tokens": 0}


class GroqProvider(AIProvider):
    name = "groq"
    priority = 20
    capabilities = frozenset({"text"})

    def __init__(self, api_key: str, model: Optional[str]):
        self.api_key = api_key
        self.model = model

    def generate_text(self, prompt: str) -> Tuple[str, Optional[Dict[str, int]]]:
        url = "https://api.groq.com/openai/v1/chat/completions"
        resp = _post(
            url,
            {"Authorization": f"Bearer {self.api_key}"},
            {"model": self.model, "messages": [{"role": "user", "content": prompt}]},
        )
        data = resp.json()
        choice = (data.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content") or ""
        if not content.strip():
            raise ProviderUnavailable("groq returned an empty text response")
        usage = data.get("usage") or {}
        return content.strip(), {"tokens": int(usage.get("completion_tokens") or 0)}


class OpenRouterProvider(AIProvider):
    name = "openrouter"
    priority = 30
    capabilities = frozenset({"text", "vision"})

    def __init__(self, api_key: str, model: Optional[str]):
        self.api_key = api_key
        self.model = model

    def generate_text(self, prompt: str) -> Tuple[str, Optional[Dict[str, int]]]:
        url = "https://openrouter.ai/api/v1/chat/completions"
        resp = _post(
            url,
            {"Authorization": f"Bearer {self.api_key}"},
            {"model": self.model, "messages": [{"role": "user", "content": prompt}]},
        )
        data = resp.json()
        choice = (data.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content") or ""
        if not content.strip():
            raise ProviderUnavailable("openrouter returned an empty text response")
        usage = data.get("usage") or {}
        return content.strip(), {"tokens": int(usage.get("completion_tokens") or 0)}


class CloudflareProvider(AIProvider):
    name = "cloudflare"
    priority = 40
    capabilities = frozenset({"text"})

    def __init__(self, api_key: str, model: Optional[str]):
        self.api_key = api_key
        self.model = model

    def generate_text(self, prompt: str) -> Tuple[str, Optional[Dict[str, int]]]:
        url = f"https://api.cloudflare.com/client/v4/workers-ai/{self.model}"
        resp = _post(
            url,
            {"Authorization": f"Bearer {self.api_key}"},
            {"input": prompt},
        )
        data = resp.json()
        parts: list = []
        for item in data.get("result") or []:
            if isinstance(item, dict) and isinstance(item.get("output"), str):
                parts.append(item["output"])
        text = " ".join(parts).strip()
        if not text:
            raise ProviderUnavailable("cloudflare returned an empty text response")
        return text, {"tokens": 0}


def create_providers(resolved: Dict[str, Any]) -> list:
    instances: list = []
    for name, config in resolved.items():
        if name == "gemini":
            instances.append(GeminiProvider(config.api_key, config.model))
        elif name == "groq":
            instances.append(GroqProvider(config.api_key, config.model))
        elif name == "openrouter":
            instances.append(OpenRouterProvider(config.api_key, config.model))
        elif name == "cloudflare":
            instances.append(CloudflareProvider(config.api_key, config.model))
    return instances
