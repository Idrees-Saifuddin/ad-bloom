import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.identity import resolve_product_identity, sanitize_copy_identity, strip_brand_from_title


def test_visible_brand_overrides_conflicting_name_and_user_brand():
    identity = resolve_product_identity(
        product_name="Rolex Chronograph Luxury Watch",
        analysis={
            "visible_brand": "LIGE",
            "brand_confidence": "high",
            "product_type": "watch",
            "visible_text": ["LIGE"],
        },
        user_brand="Rolex",
        raw_description="Rolex inspired watch",
    )
    assert identity["authoritative_brand"] == "LIGE"
    assert identity["brand_source"] == "image_analysis"
    assert identity["brand_conflict_detected"] is True
    assert "Rolex" not in identity["display_name"]
    assert "rolex" in identity["conflict_terms"]
    assert "rolex" in identity["forbidden_brands"]
    assert "lige" not in identity["forbidden_brands"]


def test_sanitize_copy_removes_forbidden_brand_everywhere():
    identity = resolve_product_identity(
        product_name="Rolex Watch",
        analysis={"visible_brand": "LIGE", "brand_confidence": "high", "product_type": "watch"},
        user_brand="Rolex",
    )
    copy_data = {
        "headline": "Rolex Elegance",
        "supporting_text": "Rolex luxury on your wrist",
        "caption": "A Rolex inspired timepiece.",
        "professional_description": "Premium Rolex-style watch.",
        "cta": "Shop Rolex Now",
        "badge": "Rolex Pick",
        "hashtags": ["#Rolex", "#LIGE", "#Watch"],
        "seo_keywords": ["Rolex watch", "LIGE watch"],
        "key_selling_points": ["Rolex style dial", "Mesh strap"],
    }
    sanitized, replaced = sanitize_copy_identity(copy_data, identity)
    joined = " ".join(
        [
            sanitized["headline"],
            sanitized["supporting_text"],
            sanitized["caption"],
            sanitized["professional_description"],
            sanitized["cta"],
            sanitized["badge"],
            *sanitized["hashtags"],
            *sanitized["seo_keywords"],
            *sanitized["key_selling_points"],
        ]
    ).lower()
    assert "rolex" not in joined
    assert "lige" in joined
    assert "rolex" in replaced
    assert "#LIGE" in sanitized["hashtags"]


def test_user_brand_used_when_image_has_no_visible_brand():
    identity = resolve_product_identity(
        product_name="Chronograph Watch",
        analysis={"visible_brand": "", "product_type": "watch"},
        user_brand="Aurora",
        raw_description="Minimal steel watch",
    )
    assert identity["authoritative_brand"] == "Aurora"
    assert identity["brand_source"] == "user_input"
    assert identity["brand_conflict_detected"] is False
    assert identity["display_name"] == "Aurora Chronograph Watch"


def test_low_confidence_visible_brand_is_ignored():
    identity = resolve_product_identity(
        product_name="Steel Watch",
        analysis={"visible_brand": "Rolex", "brand_confidence": "low", "product_type": "watch"},
        user_brand="LIGE",
    )
    assert identity["authoritative_brand"] == "LIGE"
    assert identity["brand_source"] == "user_input"
    assert identity["brand_conflict_detected"] is False


def test_strip_brand_from_title():
    assert strip_brand_from_title("LIGE · Luxury Watch", "LIGE") == "Luxury Watch"
    assert strip_brand_from_title("Luxury Watch", "LIGE") == "Luxury Watch"
