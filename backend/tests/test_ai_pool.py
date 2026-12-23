import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai.config import TASK_REGISTRY, resolve_providers
from app.ai.pool import ProviderPool
from app.ai.providers import AIProvider, ProviderUnavailable, RateLimitError
from app.ai.tracker import UsageTracker


class FakeProvider(AIProvider):
    def __init__(self, name, priority, capabilities, behavior="ok", model=None):
        self.name = name
        self.priority = priority
        self.capabilities = frozenset(capabilities)
        self.model = model
        self.behavior = behavior
        self.calls = 0

    def is_available(self):
        return True

    def generate_text(self, prompt, images=None):
        self.calls += 1
        self.last_images = images
        if callable(self.behavior):
            return self.behavior(prompt)
        if self.behavior == "rate_limit":
            raise RateLimitError(60)
        if self.behavior == "error":
            raise ProviderUnavailable("boom")
        return (f"{self.name}:{prompt}", {"tokens": 5})

    def generate_image(self, prompt, size=None):
        self.calls += 1
        if callable(self.behavior):
            return self.behavior(prompt, size)
        if self.behavior == "rate_limit":
            raise RateLimitError(60)
        if self.behavior == "error":
            raise ProviderUnavailable("boom")
        return (f"{self.name}:image:{prompt}", {"tokens": 0})


def make_pool(providers):
    return ProviderPool(providers=providers, tracker=UsageTracker())


def test_task_capability_filtering():
    vision_only = FakeProvider("vision_only", 1, ["vision"])
    groq = FakeProvider("groq", 2, ["text"])
    image_only = FakeProvider("image_only", 3, ["image"])
    pool = make_pool([vision_only, groq, image_only])
    assert pool.execute("marketing_content", request={"prompt": "x"}) is not None
    assert groq.calls == 1
    assert vision_only.calls == 0
    assert image_only.calls == 0
    assert pool.execute("product_understanding", request={"prompt": "x"}) is not None
    assert vision_only.calls == 1
    assert groq.calls == 1
    assert pool.execute("lifestyle_image_generation", request={"prompt": "x"}) is not None
    assert image_only.calls == 1


def test_priority_order():
    low = FakeProvider("low", 1, ["text"])
    high = FakeProvider("high", 10, ["text"])
    pool = make_pool([low, high])
    result = pool.execute("seo_generation", request={"prompt": "p"})
    assert result == "low:p"
    assert low.calls == 1
    assert high.calls == 0


def test_fallback_on_rate_limit():
    first = FakeProvider("first", 1, ["text"], behavior="rate_limit")
    second = FakeProvider("second", 2, ["text"])
    pool = make_pool([first, second])
    result = pool.execute("marketing_content", request={"prompt": "hello"})
    assert result == "second:hello"
    assert first.calls == 1
    assert second.calls == 1
    assert pool.tracker.is_on_cooldown("first")


def test_cooldown_excludes_provider():
    first = FakeProvider("first", 1, ["text"], behavior="rate_limit")
    second = FakeProvider("second", 2, ["text"])
    pool = make_pool([first, second])
    assert pool.execute("marketing_content", request={"prompt": "hello"}) is not None
    assert pool.execute("marketing_content", request={"prompt": "world"}) is not None
    assert first.calls == 1
    assert second.calls == 2


def test_cache_reduces_api_requests():
    provider = FakeProvider("p", 1, ["text"])
    pool = make_pool([provider])
    request = {"prompt": "same prompt"}
    assert pool.execute("marketing_content", request=request) is not None
    assert pool.execute("marketing_content", request=request) is not None
    assert provider.calls == 1
    stats = pool.tracker.stats()
    assert stats["total_requests"] == 1


def test_all_providers_fail_returns_none():
    first = FakeProvider("first", 1, ["text"], behavior="error")
    second = FakeProvider("second", 2, ["text"], behavior="error")
    pool = make_pool([first, second])
    assert pool.execute("marketing_content", request={"prompt": "x"}) is None
    assert first.calls == 1
    assert second.calls == 1
    stats = pool.tracker.stats()
    assert stats["total_failures"] == 2


def test_usage_tracking_and_cost():
    provider = FakeProvider("gemini", 1, ["text"], model="gemini-3.5-flash-lite")
    pool = make_pool([provider])
    pool.execute("marketing_content", request={"prompt": "hello world"})
    stats = pool.tracker.stats()
    assert stats["total_requests"] == 1
    assert stats["total_failures"] == 0
    assert stats["total_tokens"] == 5
    record = pool.tracker.records[0]
    assert record.provider == "gemini"
    assert record.cost > 0
    assert record.success is True


def test_resolve_providers_reads_env(monkeypatch):
    # A developer's real .env is loaded by other tests; keep it out of this one.
    for name in ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "GEMINI_MODEL", "GEMINI_IMAGE_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    resolved = resolve_providers()
    assert resolved["gemini"].available is True
    assert resolved["gemini"].model == "gemini-3.5-flash-lite"
    assert resolved["gemini"].image_model == "gemini-nano-banana-3"
    assert resolved["cloudflare"].available is False


def test_task_registry_capabilities():
    assert TASK_REGISTRY["lifestyle_image_generation"].required_capabilities == frozenset({"image"})
    assert TASK_REGISTRY["marketing_content"].required_capabilities == frozenset({"text"})
    assert TASK_REGISTRY["product_understanding"].required_capabilities == frozenset({"vision"})


def test_generate_ad_copy_uses_pool(monkeypatch):
    import app.ai.services as services

    class FakePool:
        def execute(self, task_name, request=None):
            assert task_name == "marketing_content"
            return '{"headline": "Big Sale"}'

    monkeypatch.setattr(services, "get_pool", lambda: FakePool())
    data = services.generate_ad_copy("Shoe", "sale", "instagram_post", "en")
    assert data["headline"] == "Big Sale"


def test_generate_ad_copy_returns_none_on_bad_payload(monkeypatch):
    import app.ai.services as services

    class FakePool:
        def execute(self, task_name, request=None):
            return "not json"

    monkeypatch.setattr(services, "get_pool", lambda: FakePool())
    assert services.generate_ad_copy("Shoe", "sale", "instagram_post", "en") is None


def test_generate_lifestyle_image(monkeypatch):
    import app.ai.services as services

    class FakePool:
        def execute(self, task_name, request=None):
            assert task_name == "lifestyle_image_generation"
            return b"fake-image-bytes"

    monkeypatch.setattr(services, "get_pool", lambda: FakePool())
    result = services.generate_lifestyle_image("a beach scene", size="16:9")
    assert result == b"fake-image-bytes"


def test_vision_images_are_passed_to_provider():
    vision = FakeProvider("vision", 1, ["vision"])
    pool = make_pool([vision])
    images = [{"mime_type": "image/jpeg", "data": "abc"}]
    result = pool.execute("product_understanding", request={"prompt": "describe", "images": images})
    assert result is not None
    assert vision.last_images == images


def test_image_cache_key_distinguishes_image_data():
    vision = FakeProvider("vision", 1, ["vision"])
    pool = make_pool([vision])
    request_a = {"prompt": "describe", "images": [{"mime_type": "image/jpeg", "data": "aaa"}]}
    request_b = {"prompt": "describe", "images": [{"mime_type": "image/jpeg", "data": "bbb"}]}
    assert pool.execute("product_understanding", request=request_a) is not None
    assert pool.execute("product_understanding", request=request_a) is not None
    assert vision.calls == 1
    assert pool.execute("product_understanding", request=request_b) is not None
    assert vision.calls == 2


def test_image_rate_limit_does_not_cooldown_text_tasks():
    class TextAndImageProvider(FakeProvider):
        def __init__(self):
            super().__init__("mixed", 1, ["text", "image"])

        def generate_image(self, prompt, size=None):
            raise RateLimitError(60)

    mixed = TextAndImageProvider()
    pool = make_pool([mixed])
    assert pool.execute("lifestyle_image_generation", request={"prompt": "scene"}) is None
    assert pool.tracker.is_on_cooldown("mixed:image")
    assert not pool.tracker.is_on_cooldown("mixed")
    assert pool.execute("marketing_content", request={"prompt": "copy"}) == "mixed:copy"


def test_cloudflare_requires_account_id(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    resolved = resolve_providers()
    assert resolved["cloudflare"].available is False
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "account")
    resolved = resolve_providers()
    assert resolved["cloudflare"].available is True


def test_generate_ad_copy_bilingual_uses_bilingual_task(monkeypatch):
    import app.ai.services as services

    seen = {}

    class FakePool:
        def execute(self, task_name, request=None):
            seen["task"] = task_name
            seen["prompt"] = request["prompt"]
            return (
                '{"headline":"Naya","caption":"Caption","professional_description":"Desc",'
                '"hashtags":["Sale","#Quality"],"seo_keywords":["shoe","running shoe"],'
                '"cta":"Buy","badge":"AUTO COLLECTION"}'
            )

    monkeypatch.setattr(services, "get_pool", lambda: FakePool())
    data = services.generate_ad_copy(
        "Shoe",
        "sale",
        "daraz_listing",
        "bilingual",
        raw_description="lightweight running shoe",
        product_analysis={"key_features": ["breathable"]},
        pricing={"discount_badge": "20% OFF", "currency": "PKR"},
    )
    assert seen["task"] == "bilingual_content"
    assert "professional_description" in seen["prompt"]
    assert "20% OFF" in seen["prompt"]
    assert "lightweight running shoe" in seen["prompt"]
    assert data["hashtags"] == ["#Sale", "#Quality"]
    assert data["seo_keywords"] == ["shoe", "running shoe"]
