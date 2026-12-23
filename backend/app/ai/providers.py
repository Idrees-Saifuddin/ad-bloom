import base64
import os
from typing import Any, Dict, List, Optional, Tuple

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
DEFAULT_TIMEOUT = float(os.getenv("AI_PROVIDER_TIMEOUT", "15"))
IMAGE_TIMEOUT = float(os.getenv("AI_IMAGE_TIMEOUT", "60"))
MAX_OUTPUT_TOKENS = int(os.getenv("AI_MAX_OUTPUT_TOKENS", "2048"))


def _is_rate_limit_response(resp: requests.Response) -> bool:
    if resp.status_code == 429:
        return True
    try:
        text = resp.text[:300].lower()
    except Exception:
        return False
    return any(marker in text for marker in RATE_LIMIT_MARKERS)


def _post(
    url: str,
    headers: Dict[str, str],
    payload: Dict[str, Any],
    timeout: Optional[float] = None,
) -> requests.Response:
    try:
        resp = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=timeout or DEFAULT_TIMEOUT,
        )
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
    if isinstance(output, dict):
        images = output.get("images")
        if images is None and isinstance(output.get("image"), (dict, str)):
            images = [output]
        for img in images or []:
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

    for candidate in data.get("candidates") or []:
        content = candidate.get("content") if isinstance(candidate, dict) else None
        for part in (content or {}).get("parts") or []:
            if not isinstance(part, dict):
                continue
            inline = part.get("inlineData") or part.get("inline_data")
            if isinstance(inline, dict) and inline.get("data"):
                mime = inline.get("mimeType") or inline.get("mime_type") or "image/png"
                try:
                    return {"bytes": base64.b64decode(inline["data"]), "mime_type": mime}
                except Exception:
                    continue
            if isinstance(part.get("image"), dict):
                raw = part["image"]
                try:
                    return {
                        "bytes": base64.b64decode(raw.get("data", "")),
                        "mime_type": raw.get("mimeType") or "image/png",
                    }
                except Exception:
                    continue

    for prediction in data.get("predictions") or []:
        if not isinstance(prediction, dict):
            continue
        raw = prediction.get("bytesBase64Encoded") or prediction.get("image")
        if isinstance(raw, str) and raw:
            mime = prediction.get("mimeType") or "image/png"
            try:
                return {"bytes": base64.b64decode(raw), "mime_type": mime}
            except Exception:
                continue
    return None


def _openai_content(prompt: str, images: Optional[List[Dict[str, Any]]] = None) -> Any:
    if not images:
        return prompt
    content: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]
    for image in images:
        mime = image.get("mime_type") or image.get("mimeType") or "image/jpeg"
        data = image.get("data") or ""
        if not data:
            continue
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{data}"},
            }
        )
    return content


class AIProvider:
    name: str = ""
    priority: int = 0
    capabilities: frozenset = frozenset()
    api_key: Optional[str] = None
    model: Optional[str] = None
    image_model: Optional[str] = None

    def supports_task(self, task_name: str) -> bool:
        task = TASK_REGISTRY.get(task_name)
        if task is None:
            return False
        return task.required_capabilities.issubset(self.capabilities)

    def is_available(self) -> bool:
        return bool(self.api_key)

    def generate_text(
        self,
        prompt: str,
        images: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, Optional[Dict[str, int]]]:
        raise NotImplementedError

    def generate_image(
        self,
        prompt: str,
        size: Optional[str] = None,
    ) -> Tuple[Any, Optional[Dict[str, int]]]:
        raise NotImplementedError


class GeminiProvider(AIProvider):
    name = "gemini"
    priority = 10
    capabilities = frozenset({"text", "vision", "image"})

    def __init__(self, api_key: str, model: Optional[str], image_model: Optional[str] = None):
        self.api_key = api_key
        self.model = model
        self.image_model = image_model or "gemini-nano-banana-3"

    def generate_text(
        self,
        prompt: str,
        images: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, Optional[Dict[str, int]]]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        parts: List[Dict[str, Any]] = [{"text": prompt}]
        for image in images or []:
            data = image.get("data")
            if not data:
                continue
            parts.append(
                {
                    "inlineData": {
                        "mimeType": image.get("mime_type") or image.get("mimeType") or "image/jpeg",
                        "data": data,
                    }
                }
            )
        resp = _post(
            url,
            {"x-goog-api-key": self.api_key},
            {
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {
                    "temperature": 0.55,
                    "maxOutputTokens": MAX_OUTPUT_TOKENS,
                },
            },
        )
        data = resp.json()
        text_parts: list = []
        for candidate in data.get("candidates") or []:
            for part in (candidate.get("content") or {}).get("parts") or []:
                if part.get("text") and not part.get("thought"):
                    text_parts.append(part["text"])
        text = "".join(text_parts).strip()
        if not text:
            raise ProviderUnavailable("gemini returned an empty text response")
        usage = data.get("usageMetadata") or {}
        return text, {"tokens": int(usage.get("totalTokenCount") or 0)}

    def generate_image(
        self,
        prompt: str,
        size: Optional[str] = None,
    ) -> Tuple[Any, Optional[Dict[str, int]]]:
        model = self.image_model or self.model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        generation_config: Dict[str, Any] = {"responseModalities": ["IMAGE"]}
        if size:
            generation_config["imageConfig"] = {"aspectRatio": size}
        payload: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }
        resp = _post(
            url,
            {"x-goog-api-key": self.api_key},
            payload,
            timeout=IMAGE_TIMEOUT,
        )
        data = resp.json()
        image = extract_image_payload(data)
        if image is None:
            raise ProviderUnavailable("gemini returned no image payload")
        usage = data.get("usageMetadata") or {}
        return image, {"tokens": int(usage.get("totalTokenCount") or 0)}


class GroqProvider(AIProvider):
    name = "groq"
    priority = 20
    capabilities = frozenset({"text"})

    def __init__(self, api_key: str, model: Optional[str]):
        self.api_key = api_key
        self.model = model

    def generate_text(
        self,
        prompt: str,
        images: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, Optional[Dict[str, int]]]:
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": _openai_content(prompt, images)}],
            "max_tokens": min(MAX_OUTPUT_TOKENS, 2048),
        }
        resp = _post(url, {"Authorization": f"Bearer {self.api_key}"}, payload)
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

    def generate_text(
        self,
        prompt: str,
        images: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, Optional[Dict[str, int]]]:
        url = "https://openrouter.ai/api/v1/chat/completions"
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": _openai_content(prompt, images)}],
            "max_tokens": min(MAX_OUTPUT_TOKENS, 1800),
        }
        resp = _post(url, {"Authorization": f"Bearer {self.api_key}"}, payload)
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

    def __init__(
        self,
        api_key: str,
        model: Optional[str],
        account_id: Optional[str] = None,
    ):
        self.api_key = api_key
        self.model = model
        self.account_id = account_id

    def is_available(self) -> bool:
        return bool(self.api_key and self.account_id)

    def generate_text(
        self,
        prompt: str,
        images: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[str, Optional[Dict[str, int]]]:
        if not self.account_id:
            raise ProviderUnavailable("CLOUDFLARE_ACCOUNT_ID is not configured")
        url = f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}/ai/run/{self.model}"
        payload: Dict[str, Any] = {
            "messages": [{"role": "user", "content": _openai_content(prompt, images)}],
            "max_tokens": min(MAX_OUTPUT_TOKENS, 2048),
        }
        resp = _post(url, {"Authorization": f"Bearer {self.api_key}"}, payload)
        data = resp.json()
        result = data.get("result")
        text = ""
        if isinstance(result, dict):
            if result.get("choices"):  # chat models answer in the OpenAI shape
                text = (result["choices"][0].get("message") or {}).get("content") or ""
            elif isinstance(result.get("response"), str):
                text = result["response"]
            elif isinstance(result.get("response"), dict):
                choices = result["response"].get("choices") or []
                if choices:
                    text = (choices[0].get("message") or {}).get("content") or ""
        elif isinstance(result, list):
            parts: list = []
            for item in result:
                if isinstance(item, dict) and isinstance(item.get("output"), str):
                    parts.append(item["output"])
            text = " ".join(parts)
        if not text.strip():
            raise ProviderUnavailable("cloudflare returned an empty text response")
        return text.strip(), {"tokens": 0}


def create_providers(resolved: Dict[str, Any]) -> list:
    instances: list = []
    for key, config in resolved.items():
        name = key.split("#")[0]
        before = len(instances)
        if name == "gemini":
            instances.append(
                GeminiProvider(
                    config.api_key,
                    config.model,
                    getattr(config, "image_model", None),
                )
            )
        elif name == "groq":
            instances.append(GroqProvider(config.api_key, config.model))
        elif name == "openrouter":
            instances.append(OpenRouterProvider(config.api_key, config.model))
        elif name == "cloudflare":
            instances.append(
                CloudflareProvider(
                    config.api_key,
                    config.model,
                    getattr(config, "account_id", None),
                )
            )
        if len(instances) > before:
            instances[-1].name = key  # separate name, so each key has its own cooldown
    return instances
