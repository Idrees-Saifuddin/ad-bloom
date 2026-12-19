import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai import providers


class FakeResponse:
    def __init__(self, data, status_code=200, text=""):
        self._data = data
        self.status_code = status_code
        self.text = text
        self.headers = {}

    def json(self):
        return self._data


def test_gemini_text_sends_inline_images(monkeypatch):
    captured = {}

    def fake_post(url, headers, payload, timeout=None):
        captured.update({"url": url, "headers": headers, "payload": payload, "timeout": timeout})
        return FakeResponse(
            {
                "candidates": [{"content": {"parts": [{"text": "ok"}]}}],
                "usageMetadata": {"totalTokenCount": 12},
            }
        )

    monkeypatch.setattr(providers, "_post", fake_post)
    provider = providers.GeminiProvider("key", "gemini-3.5-flash-lite")
    text, usage = provider.generate_text(
        "describe",
        images=[{"mime_type": "image/jpeg", "data": base64.b64encode(b"img").decode()}],
    )
    assert text == "ok"
    assert usage["tokens"] == 12
    parts = captured["payload"]["contents"][0]["parts"]
    assert parts[0] == {"text": "describe"}
    assert parts[1]["inlineData"]["mimeType"] == "image/jpeg"
    assert captured["url"].endswith("gemini-3.5-flash-lite:generateContent")


def test_gemini_image_uses_generate_content_and_extracts_inline_data(monkeypatch):
    image_b64 = base64.b64encode(b"fake-png-bytes").decode()
    captured = {}

    def fake_post(url, headers, payload, timeout=None):
        captured["url"] = url
        captured["payload"] = payload
        return FakeResponse(
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "inlineData": {
                                        "mimeType": "image/png",
                                        "data": image_b64,
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        )

    monkeypatch.setattr(providers, "_post", fake_post)
    provider = providers.GeminiProvider(
        "key",
        "gemini-3.5-flash-lite",
        image_model="gemini-nano-banana-3",
    )
    image, _ = provider.generate_image("a lifestyle scene", size="1:1")
    assert image["bytes"] == b"fake-png-bytes"
    assert image["mime_type"] == "image/png"
    assert captured["url"].endswith("gemini-nano-banana-3:generateContent")
    assert captured["payload"]["generationConfig"]["responseModalities"] == ["IMAGE"]
    assert captured["payload"]["generationConfig"]["imageConfig"] == {"aspectRatio": "1:1"}


def test_openrouter_sends_vision_content_and_token_cap(monkeypatch):
    captured = {}

    def fake_post(url, headers, payload, timeout=None):
        captured["payload"] = payload
        return FakeResponse(
            {
                "choices": [{"message": {"content": "hello"}}],
                "usage": {"completion_tokens": 3},
            }
        )

    monkeypatch.setattr(providers, "_post", fake_post)
    provider = providers.OpenRouterProvider("key", "google/gemini-3.5-flash-lite")
    provider.generate_text(
        "look",
        images=[{"mime_type": "image/png", "data": base64.b64encode(b"img").decode()}],
    )
    content = captured["payload"]["messages"][0]["content"]
    assert content[0] == {"type": "text", "text": "look"}
    assert content[1]["type"] == "image_url"
    assert captured["payload"]["max_tokens"] <= 1800
