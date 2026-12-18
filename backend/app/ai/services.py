import json
import re
from typing import Any, Dict, List, Optional

from .config import TASK_REGISTRY
from .pool import get_pool


def build_copy_prompt(product_name: str, style: str, platform: str, language: str) -> str:
    prompt = f"""
You are an expert e-commerce copywriter. Create a high-converting social media ad campaign for the product described below:
- Product Name: {product_name}
- Aesthetic/Style: {style}
- Social Media Platform: {platform}
- Target Language: {language} (If 'bilingual', provide headline/caption in English with a secondary translated tagline).

Return ONLY a valid raw JSON object without markdown formatting, code blocks, or extra text:
{{
  "headline": "A short, punchy 3-6 word headline",
  "caption": "An engaging 2-3 sentence ad caption highlighting benefits and value proposition.",
  "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"],
  "cta": "Call to action button phrase (e.g. Shop Now, Claim Offer, Explore Collection)",
  "badge": "A short badge text (2-4 words, e.g. PREMIUM QUALITY, LIMITED EDITION, 30% OFF)"
}}
"""
    return prompt


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned)
    return cleaned


def generate_ad_copy(product_name: str, style: str, platform: str, language: str) -> Optional[Dict[str, Any]]:
    prompt = build_copy_prompt(product_name, style, platform, language)
    text = get_pool().execute("marketing_content", request={"prompt": prompt})
    if not text:
        return None
    try:
        parsed = json.loads(_strip_code_fences(text))
    except (ValueError, TypeError):
        return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def analyze_product(image_paths: List[str]) -> Optional[Dict[str, Any]]:
    if not image_paths:
        return None
    prompt = (
        "Analyze the following product images and identify the product characteristics: "
        + "; ".join(image_paths)
    )
    text = get_pool().execute("product_understanding", request={"prompt": prompt})
    if not text:
        return None
    try:
        parsed = json.loads(_strip_code_fences(text))
    except (ValueError, TypeError):
        return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def generate_lifestyle_image(prompt: str, size: Optional[str] = None) -> Optional[bytes]:
    request: Dict[str, Any] = {"prompt": prompt}
    if size:
        request["size"] = size
    result = get_pool().execute("lifestyle_image_generation", request=request)
    if isinstance(result, (bytes, bytearray)):
        return bytes(result)
    return None
