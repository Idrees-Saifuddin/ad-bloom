import os
from dataclasses import dataclass
from typing import Dict, Optional, Tuple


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
    extra_envs: Tuple[str, ...] = ()
    image_model_env: Optional[str] = None
    default_image_model: Optional[str] = None


PROVIDER_SPECS: list = [
    ProviderSpec(
        "gemini",
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite",
        frozenset({"text", "vision", "image"}),
        10,
        image_model_env="GEMINI_IMAGE_MODEL",
        default_image_model="gemini-nano-banana-3",
    ),
    ProviderSpec(
        "groq",
        "GROQ_API_KEY",
        "GROQ_MODEL",
        "openai/gpt-oss-20b",
        frozenset({"text"}),
        20,
    ),
    ProviderSpec(
        "openrouter",
        "OPENROUTER_API_KEY",
        "OPENROUTER_MODEL",
        "google/gemini-3.5-flash-lite",
        frozenset({"text", "vision"}),
        30,
    ),
    ProviderSpec(
        "cloudflare",
        "CLOUDFLARE_API_TOKEN",
        "CLOUDFLARE_WORKERS_MODEL",
        "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        frozenset({"text"}),
        40,
        optional=True,
        extra_envs=("CLOUDFLARE_ACCOUNT_ID",),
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
    image_model: Optional[str] = None
    account_id: Optional[str] = None


def resolve_providers() -> Dict[str, ProviderConfig]:
    resolved: Dict[str, ProviderConfig] = {}
    for spec in PROVIDER_SPECS:
        api_key = os.getenv(spec.api_key_env) if spec.api_key_env else None
        model_env = os.getenv(spec.model_env) if spec.model_env else None
        model = model_env or spec.default_model
        image_model = None
        if spec.image_model_env:
            image_model = os.getenv(spec.image_model_env) or spec.default_image_model
        account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID") if "CLOUDFLARE_ACCOUNT_ID" in spec.extra_envs else None
        available = bool(api_key) and all(os.getenv(env_name) for env_name in spec.extra_envs)
        resolved[spec.name] = ProviderConfig(
            name=spec.name,
            api_key=api_key,
            model=model,
            capabilities=spec.capabilities,
            priority=spec.priority,
            available=available,
            image_model=image_model,
            account_id=account_id,
        )
    return resolved
