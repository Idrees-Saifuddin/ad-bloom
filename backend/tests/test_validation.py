import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.validation import validate_rendered_ad


def _cutout():
    image = Image.new("RGBA", (300, 240), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([40, 30, 260, 210], radius=24, fill=(160, 50, 70, 255))
    for x in range(55, 245, 10):
        draw.line([(x, 45), (x, 195)], fill=(230, 220, 210, 255), width=2)
    return image


def test_blank_and_missing_product_output_fails_validation():
    image = Image.new("RGB", (500, 500), (30, 30, 30))
    metadata = {"mode": "studio", "text_boxes": [], "product_box": None}
    report = validate_rendered_ad(
        image=image,
        metadata=metadata,
        cutout_img=_cutout(),
        copy={},
        identity={},
        pricing=None,
        expected_width=500,
        expected_height=500,
    )
    assert report["passed"] is False
    failed = {check["id"] for check in report["checks"] if check["status"] == "fail"}
    assert "image_integrity" in failed
    assert "product_visibility" in failed


def test_brand_leak_fails_validation():
    image = Image.new("RGB", (500, 500), (80, 80, 80))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, 250, 500], fill=(200, 200, 200))
    draw.ellipse([100, 100, 400, 400], fill=(50, 50, 70))
    metadata = {
        "mode": "studio",
        "product_box": [100, 100, 400, 400],
        "text_boxes": [
            {
                "role": "headline",
                "text": "ROLEX WATCH",
                "box": [20, 20, 300, 60],
                "contrast_ratio": 10.0,
                "font_size": 30,
            }
        ],
    }
    report = validate_rendered_ad(
        image=image,
        metadata=metadata,
        cutout_img=_cutout(),
        copy={"headline": "ROLEX WATCH"},
        identity={
            "authoritative_brand": "LIGE",
            "forbidden_brands": ["rolex"],
            "brand_conflict_detected": True,
        },
        pricing=None,
        expected_width=500,
        expected_height=500,
    )
    assert report["passed"] is False
    assert any(check["id"] == "branding_integrity" and check["status"] == "fail" for check in report["checks"])


def test_missing_price_when_pricing_supplied_fails_validation():
    cutout = _cutout()
    image = Image.new("RGB", (600, 600), (40, 40, 40))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, 300, 600], fill=(150, 150, 150))
    draw.rectangle([150, 120, 450, 420], fill=(90, 20, 30))
    metadata = {
        "mode": "studio",
        "product_box": [150, 120, 450, 420],
        "text_boxes": [
            {
                "role": "headline",
                "text": "Great Product",
                "box": [40, 40, 360, 80],
                "contrast_ratio": 8.0,
                "font_size": 30,
            }
        ],
    }
    report = validate_rendered_ad(
        image=image,
        metadata=metadata,
        cutout_img=cutout,
        copy={"headline": "Great Product"},
        identity={},
        pricing={"original_price": 2000, "discounted_price": 1500, "currency": "PKR"},
        expected_width=600,
        expected_height=600,
    )
    assert report["passed"] is False
    assert any(check["id"] == "pricing" and check["status"] == "fail" for check in report["checks"])


def test_generated_lifestyle_scene_warns():
    cutout = _cutout()
    image = Image.new("RGB", (400, 400), (50, 70, 90))
    draw = ImageDraw.Draw(image)
    for x in range(0, 400, 20):
        draw.line([(x, 0), (x, 400)], fill=(70 + (x % 60), 90, 110), width=2)
    metadata = {
        "mode": "generated_lifestyle",
        "product_box": [100, 100, 300, 300],
        "warnings": ["AI lifestyle scene may alter product details."],
        "text_boxes": [
            {
                "role": "headline",
                "text": "Scene",
                "box": [30, 30, 200, 70],
                "contrast_ratio": 8.0,
                "font_size": 28,
            }
        ],
    }
    report = validate_rendered_ad(
        image=image,
        metadata=metadata,
        cutout_img=cutout,
        copy={"headline": "Scene"},
        identity={},
        pricing=None,
        expected_width=400,
        expected_height=400,
    )
    assert any(
        check["id"] == "integration" and check["status"] == "warn" for check in report["checks"]
    )
    assert report["warnings"]
