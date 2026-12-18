import os
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class TaskSpec:
    name: str
    description: str
    required_capabilities: frozenset


TASK_REGISTRY: Dict[str, TaskSpec] = {
    "product_understanding": TaskSpec(
        "product_understanding",
        "Analyze product images and identify product characteristics.",
        frozenset({"vision"}),
    ),
    "marketing_content": TaskSpec(
        "marketing_content",
        "Generate product descriptions, advertising headlines, captions, and promotional copy.",
        frozenset({"text"}),
    ),
    "bilingual_content": TaskSpec(
        "bilingual_content",
        "Generate English, Urdu, and bilingual marketing content.",
        frozenset({"text"}),
    ),
    "seo_generation": TaskSpec(
        "seo_generation",
        "Generate hashtags, search keywords, and optimized product titles.",
        frozenset({"text"}),
    ),
    "creative_recommendations": TaskSpec(
        "creative_recommendations",
        "Recommend advertising styles, backgrounds, colors, and layouts.",
        frozenset({"text"}),
    ),
    "lifestyle_image_generation": TaskSpec(
        "lifestyle_image_generation",
        "Generate AI-powered lifestyle scenes using compatible image-generation models.",
        frozenset({"image"}),
    ),
}


@dataclass(frozen=True)
class ProviderSpec:
    name: str
    api_key_env: Optional[str]
    model_env: Optional[str]
    default_model: Optional[str]
    capabilities: frozenset
    priority: int
    optional: bool = False


PROVIDER_SPECS: list = [
    ProviderSpec(
        "gemini",
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "gemini-3.6-flash",
        frozenset({"text", "vision", "image"}),
        10,
    ),
    ProviderSpec(
        "groq",
        "GROQ_API_KEY",
        "GROQ_MODEL",
        "llama-3.1-8b-instant",
        frozenset({"text"}),
        20,
    ),
    ProviderSpec(
        "openrouter",
        "OPENROUTER_API_KEY",
        "OPENROUTER_MODEL",
        "google/gemini-2.5-flash",
        frozenset({"text", "vision"}),
        30,
    ),
    ProviderSpec(
        "cloudflare",
        "CLOUDFLARE_API_TOKEN",
        "CLOUDFLARE_WORKERS_MODEL",
        "@cf/aiproxy/gemini-2.5-flash",
        frozenset({"text"}),
        40,
        optional=True,
    ),
]


@dataclass
class ProviderConfig:
    name: str
    api_key: Optional[str]
    model: Optional[str]
    capabilities: frozenset
    priority: int
    available: bool


def resolve_providers() -> Dict[str, ProviderConfig]:
    resolved: Dict[str, ProviderConfig] = {}
    for spec in PROVIDER_SPECS:
        api_key = os.getenv(spec.api_key_env) if spec.api_key_env else None
        model_env = os.getenv(spec.model_env) if spec.model_env else None
        model = model_env or spec.default_model
        resolved[spec.name] = ProviderConfig(
            name=spec.name,
            api_key=api_key,
            model=model,
            capabilities=spec.capabilities,
            priority=spec.priority,
            available=bool(api_key),
        )
    return resolved
