from types import SimpleNamespace

from app.ai import keys
from app.ai.config import resolve_providers
from app.ai.pool import ProviderPool
from app.ai.providers import create_providers
from app.ai.tracker import UsageTracker


def _clear(monkeypatch):
    for name in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"):
        for suffix in ("", *(f"_{n}" for n in range(2, keys.MAX_KEYS + 1))):
            monkeypatch.delenv(name + suffix, raising=False)
    monkeypatch.setattr(keys, "_resting", {})


def test_numbered_keys_become_separate_providers(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "a")
    monkeypatch.setenv("GEMINI_API_KEY_3", "c")  # a gap is allowed
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN_2", "t")
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID_2", "acc")

    providers = {p.name: p for p in create_providers(resolve_providers()) if p.is_available()}

    assert sorted(providers) == ["cloudflare", "gemini", "gemini#2"]
    assert providers["gemini#2"].api_key == "c"
    assert providers["cloudflare"].account_id == "acc"


def test_pool_moves_to_next_key_when_one_is_exhausted(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("GROQ_API_KEY", "empty")
    monkeypatch.setenv("GROQ_API_KEY_2", "full")

    def fake_post(url, headers=None, **_):
        if headers["Authorization"] == "Bearer empty":
            return SimpleNamespace(status_code=429, headers={}, text="quota exceeded")
        body = {"choices": [{"message": {"content": "hello"}}]}
        return SimpleNamespace(status_code=200, headers={}, text="", json=lambda: body)

    monkeypatch.setattr("app.ai.providers.requests.post", fake_post)
    pool = ProviderPool(create_providers(resolve_providers()), UsageTracker())

    assert pool.execute("marketing_content", {"prompt": "x"}) == "hello"


def test_image_keys_rotate_and_rest(monkeypatch):
    _clear(monkeypatch)
    used = []

    def send(key):
        used.append(key)
        return SimpleNamespace(status_code=429 if key == "a" else 200, headers={})

    creds = [("a",), ("b",)]
    assert keys.post_with_keys("image", creds, send).status_code == 200
    assert keys.post_with_keys("image", creds, send).status_code == 200
    assert used == ["a", "b", "b"]  # "a" is not retried while resting
