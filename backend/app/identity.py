from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional

KNOWN_BRAND_TERMS = (
    "rolex",
    "omega",
    "casio",
    "seiko",
    "citizen",
    "tag heuer",
    "tissot",
    "longines",
    "fossil",
    "daniel wellington",
    "patek philippe",
    "audemars piguet",
    "vacheron constantin",
    "jaeger-lecoultre",
    "panerai",
    "hublot",
    "breitling",
    "tudor",
    "rado",
    "mido",
    "hamilton",
    "orient",
    "g-shock",
    "lige",
    "curren",
    "naviforce",
    "poedagar",
    "nike",
    "adidas",
    "puma",
    "reebok",
    "under armour",
    "new balance",
    "asics",
    "skechers",
    "converse",
    "vans",
    "gucci",
    "armani",
    "emporio armani",
    "versace",
    "prada",
    "dior",
    "chanel",
    "hermes",
    "louis vuitton",
    "burberry",
    "calvin klein",
    "tommy hilfiger",
    "ralph lauren",
    "michael kors",
    "coach",
    "guess",
    "fendi",
    "balenciaga",
    "apple",
    "samsung",
    "sony",
    "xiaomi",
    "huawei",
    "oneplus",
    "oppo",
    "vivo",
    "realme",
    "dell",
    "hp",
    "lenovo",
    "asus",
    "acer",
    "msi",
    "bose",
    "jbl",
    "beats",
    "logitech",
    "razer",
    "corsair",
    "dyson",
    "philips",
    "braun",
    "oral-b",
    "nivea",
    "loreal",
    "maybelline",
    "mac",
    "estee lauder",
    "clinique",
    "the ordinary",
    "cerave",
    "neutrogena",
    "dove",
    "pantene",
    "coca-cola",
    "pepsi",
    "nestle",
    "oreo",
    "cadbury",
    "dairy milk",
    "maggi",
    "knorr",
    "lipton",
    "nescafe",
    "starbucks",
    "toyota",
    "honda",
    "nissan",
    "bmw",
    "mercedes",
    "audi",
    "tesla",
    "ferrari",
    "lamborghini",
)

_EMPTY_BRAND_VALUES = {
    "",
    "none",
    "null",
    "n/a",
    "na",
    "unknown",
    "not visible",
    "no visible brand",
    "no brand",
    "unreadable",
    "illegible",
    "not readable",
    "not clearly visible",
}


def normalize_visible_brand(analysis: Optional[Dict[str, Any]]) -> Optional[str]:
    if not isinstance(analysis, dict):
        return None
    raw = analysis.get("visible_brand")
    if raw is None:
        return None
    brand = re.sub(r"\s+", " ", str(raw)).strip().strip("\"'.,:;")
    if brand.lower() in _EMPTY_BRAND_VALUES:
        return None
    if len(brand) > 32:
        brand = brand[:32].strip()

    confidence = analysis.get("brand_confidence")
    if confidence is not None:
        if isinstance(confidence, str):
            lowered = confidence.strip().lower()
            mapping = {"high": 0.9, "medium": 0.65, "low": 0.3}
            if lowered in mapping:
                confidence_value = mapping[lowered]
            else:
                try:
                    confidence_value = float(lowered)
                except ValueError:
                    confidence_value = 0.7
        else:
            try:
                confidence_value = float(confidence)
            except (TypeError, ValueError):
                confidence_value = 0.7
        if confidence_value < 0.45:
            return None
    return brand


def find_known_brands(text: Optional[str], exclude: Iterable[str] = ()) -> List[str]:
    if not text:
        return []
    excluded = {item.lower() for item in exclude if item}
    lowered = str(text).lower()
    found: List[str] = []
    for term in KNOWN_BRAND_TERMS:
        if term in excluded:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", lowered):
            found.append(term)
    return sorted(set(found), key=len, reverse=True)


def _clean_brand_input(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    brand = re.sub(r"\s+", " ", str(value)).strip().strip("\"'.,:;")
    if brand.lower() in _EMPTY_BRAND_VALUES:
        return None
    return brand[:32].strip() or None


def resolve_product_identity(
    product_name: str,
    analysis: Optional[Dict[str, Any]] = None,
    user_brand: str = "",
    raw_description: str = "",
) -> Dict[str, Any]:
    visual_brand = normalize_visible_brand(analysis)
    supplied_brand = _clean_brand_input(user_brand)
    clean_name = re.sub(r"\s+", " ", (product_name or "").strip())

    brand_conflict = False
    conflict_terms: List[str] = []
    authoritative_brand: Optional[str] = None
    brand_source = "none"
    product_type = ""
    if isinstance(analysis, dict):
        product_type = str(analysis.get("product_type") or "").strip()

    if visual_brand:
        authoritative_brand = visual_brand
        brand_source = "image_analysis"
        name_brands = find_known_brands(clean_name, exclude=[visual_brand.lower()])
        if name_brands:
            brand_conflict = True
            conflict_terms.extend(name_brands)
        if supplied_brand and supplied_brand.lower() != visual_brand.lower():
            brand_conflict = True
            conflict_terms.append(supplied_brand.lower())

        if brand_conflict:
            label = product_type.title() if product_type else "Product"
            if visual_brand.lower() in label.lower():
                display_name = label
            else:
                display_name = f"{visual_brand} {label}"
            # Strip any conflicting brand tokens remaining in the generated display name.
            for term in conflict_terms:
                display_name = re.sub(
                    rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])",
                    "",
                    display_name,
                    flags=re.IGNORECASE,
                )
            display_name = re.sub(r"\s+", " ", display_name).strip() or visual_brand
        elif visual_brand.lower() in clean_name.lower():
            display_name = clean_name
        else:
            display_name = f"{visual_brand} {clean_name}".strip()
    else:
        if supplied_brand:
            authoritative_brand = supplied_brand
            brand_source = "user_input"
            if supplied_brand.lower() in clean_name.lower():
                display_name = clean_name
            else:
                display_name = f"{supplied_brand} {clean_name}".strip()
        else:
            display_name = clean_name

    allowed_for_forbidden = set()
    if authoritative_brand:
        allowed_for_forbidden.add(authoritative_brand.lower())
    allowed_for_forbidden.update(term.lower() for term in find_known_brands(clean_name))
    if visual_brand:
        allowed_for_forbidden.add(visual_brand.lower())
    forbidden = [term for term in KNOWN_BRAND_TERMS if term.lower() not in allowed_for_forbidden]
    for term in conflict_terms:
        if term not in forbidden:
            forbidden.insert(0, term)

    return {
        "authoritative_brand": authoritative_brand,
        "brand_source": brand_source,
        "display_name": display_name,
        "brand_conflict_detected": brand_conflict,
        "conflict_terms": sorted(set(conflict_terms)),
        "forbidden_brands": forbidden,
        "visible_text": analysis.get("visible_text") if isinstance(analysis, dict) else None,
        "product_type": product_type,
        "raw_description": raw_description,
    }


def _replace_brand_terms(text: str, forbidden: List[str], replacement: str) -> tuple[str, List[str]]:
    if not text:
        return text, []
    found: List[str] = []
    updated = text
    for term in sorted(forbidden, key=len, reverse=True):
        pattern = re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", re.IGNORECASE)
        if pattern.search(updated):
            found.append(term)
            updated = pattern.sub(replacement, updated)
    if found:
        updated = re.sub(r"\s{2,}", " ", updated).strip()
    return updated, found


def sanitize_copy_identity(copy_data: Dict[str, Any], identity: Dict[str, Any]) -> tuple[Dict[str, Any], List[str]]:
    forbidden = list(identity.get("forbidden_brands") or [])
    if not forbidden:
        return copy_data, []
    replacement = identity.get("authoritative_brand") or identity.get("display_name") or ""
    sanitized: Dict[str, Any] = dict(copy_data)
    replaced_terms: List[str] = []
    for key in (
        "headline",
        "caption",
        "professional_description",
        "supporting_text",
        "cta",
        "badge",
    ):
        value = sanitized.get(key)
        if isinstance(value, str):
            updated, found = _replace_brand_terms(value, forbidden, replacement)
            sanitized[key] = updated
            replaced_terms.extend(found)
    for key in ("hashtags", "seo_keywords", "key_selling_points"):
        value = sanitized.get(key)
        if isinstance(value, list):
            cleaned: List[str] = []
            for item in value:
                if not isinstance(item, str):
                    continue
                updated, found = _replace_brand_terms(item, forbidden, replacement)
                replaced_terms.extend(found)
                for term in forbidden:
                    if updated.lower() == f"#{term}":
                        updated = f"#{replacement}" if replacement else ""
                if updated:
                    cleaned.append(updated)
            sanitized[key] = cleaned
    return sanitized, sorted(set(replaced_terms))


def strip_brand_from_title(title: str, brand: Optional[str]) -> str:
    if not title or not brand:
        return title
    cleaned = re.sub(
        rf"^\s*{re.escape(brand)}\s*[·|\-–—:]?\s*",
        "",
        title,
        flags=re.IGNORECASE,
    ).strip()
    return cleaned or title
