import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.identity import resolve_product_identity, sanitize_copy_identity
from app.templates import TEMPLATE_KEYS, render_ad
from app.validation import validate_rendered_ad


def _product_cutout():
    image = Image.new("RGBA", (640, 480), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([90, 50, 550, 430], radius=54, fill=(32, 36, 46, 255))
    draw.rounded_rectangle([130, 90, 510, 390], radius=38, fill=(180, 190, 205, 255))
    draw.ellipse([210, 150, 430, 370], fill=(18, 22, 32, 255))
    draw.ellipse([250, 190, 390, 330], fill=(228, 232, 238, 255))
    for x in range(120, 530, 22):
        draw.line([(x, 70), (x, 410)], fill=(96, 104, 120, 255), width=3)
    draw.rectangle([285, 220, 355, 260], fill=(180, 40, 50, 255))
    return image


@pytest.fixture(scope="module")
def cutout():
    return _product_cutout()


@pytest.fixture(scope="module")
def identity():
    return resolve_product_identity(
        product_name="Rolex Luxury Watch",
        analysis={
            "visible_brand": "LIGE",
            "brand_confidence": "high",
            "product_type": "watch",
            "visible_text": ["LIGE"],
        },
        user_brand="Rolex",
    )


@pytest.fixture(scope="module")
def copy_data(identity):
    raw = {
        "headline": "Elegance in Matte Black",
        "supporting_text": "Precision on your wrist.",
        "caption": "A refined LIGE watch for modern style.",
        "professional_description": "A refined LIGE watch with textured strap.",
        "cta": "Shop Now",
        "badge": "33% OFF",
        "discount_badge": "33% OFF",
        "key_selling_points": ["Textured mesh strap", "Bold black dial"],
        "hashtags": ["#LIGE", "#Watch"],
        "seo_keywords": ["LIGE watch"],
    }
    sanitized, _ = sanitize_copy_identity(raw, identity)
    return sanitized


@pytest.fixture(scope="module")
def pricing():
    return {"original_price": 15000, "discounted_price": 9999, "currency": "PKR", "discount_badge": "33% OFF"}


@pytest.mark.parametrize("template", list(TEMPLATE_KEYS))
def test_every_template_renders_valid_square_ad(template, cutout, identity, copy_data, pricing):
    image, metadata = render_ad(
        cutout_img=cutout,
        template=template,
        width=1080,
        height=1080,
        copy=copy_data,
        identity=identity,
        pricing=pricing,
    )
    assert image.size == (1080, 1080)
    assert metadata["template"] == template
    assert metadata["mode"] == "studio"
    assert metadata["product_box"]
    assert metadata["text_boxes"]
    report = validate_rendered_ad(
        image=image,
        metadata=metadata,
        cutout_img=cutout,
        copy=copy_data,
        identity=identity,
        pricing=pricing,
        expected_width=1080,
        expected_height=1080,
    )
    assert report["passed"] is True
    assert report["score"] >= 95
    assert not report["errors"]
    roles = [box["role"] for box in metadata["text_boxes"]]
    assert "headline" in roles
    assert "price" in roles
    duplicates = [box for box in metadata["text_boxes"] if box["role"] == "discount_badge"]
    assert len(duplicates) == 1


@pytest.mark.parametrize(
    "width,height",
    [(1080, 1080), (1080, 1350), (1080, 1920), (1200, 1500), (1200, 628)],
)
def test_export_sizes_render_with_visible_product(width, height, cutout, identity, copy_data, pricing):
    image, metadata = render_ad(
        cutout_img=cutout,
        template="luxury",
        width=width,
        height=height,
        copy=copy_data,
        identity=identity,
        pricing=pricing,
    )
    assert image.size == (width, height)
    x1, y1, x2, y2 = metadata["product_box"]
    assert x2 - x1 >= min(width, height) * 0.18
    assert y2 - y1 >= min(width, height) * 0.18
    report = validate_rendered_ad(
        image=image,
        metadata=metadata,
        cutout_img=cutout,
        copy=copy_data,
        identity=identity,
        pricing=pricing,
        expected_width=width,
        expected_height=height,
    )
    assert report["passed"] is True


def test_urdu_headline_renders_with_rtl_font(cutout, identity, pricing):
    urdu_copy = {
        "headline": "خوبصورت طرز",
        "supporting_text": "آپ کی کلائی پر شان",
        "caption": "شاندار گھڑی",
        "professional_description": "اعلیٰ معیار کی گھڑی",
        "cta": "ابھی خریدیں",
        "badge": "33% OFF",
        "discount_badge": "33% OFF",
        "key_selling_points": [],
        "hashtags": [],
        "seo_keywords": [],
    }
    image, metadata = render_ad(
        cutout_img=cutout,
        template="luxury",
        width=1080,
        height=1080,
        copy=urdu_copy,
        identity=identity,
        pricing=pricing,
    )
    assert image.size == (1080, 1080)
    headline = next(box for box in metadata["text_boxes"] if box["role"] == "headline")
    assert headline["text"]
    assert "خوبصورت" in headline["text"] or "طرز" in headline["text"]


def test_accents_scale_and_position_options(cutout, identity, copy_data, pricing):
    image, metadata = render_ad(
        cutout_img=cutout,
        template="ecommerce",
        width=1080,
        height=1080,
        copy=copy_data,
        identity=identity,
        pricing=pricing,
        accent_color="#0f766e",
        product_scale=0.85,
        product_position="left",
    )
    x1, _, x2, _ = metadata["product_box"]
    assert x1 < 200
    assert tuple(metadata["palette"]["accent"]) == (15, 118, 110)
    assert image.size == (1080, 1080)


def test_generated_scene_path_marks_warning(cutout, identity, copy_data, pricing):
    background = Image.new("RGB", (1080, 1080), (30, 60, 80))
    draw = ImageDraw.Draw(background)
    draw.rectangle([0, 700, 1080, 1080], fill=(120, 90, 60))
    image, metadata = render_ad(
        cutout_img=cutout,
        template="lifestyle",
        width=1080,
        height=1080,
        copy=copy_data,
        identity=identity,
        pricing=pricing,
        background_image=background,
    )
    assert metadata["mode"] == "generated_lifestyle"
    assert metadata["warnings"]
    assert any("AI" in warning or "lifestyle" in warning.lower() for warning in metadata["warnings"])
    assert image.size == (1080, 1080)
