import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.offers import build_pricing, parse_price


def test_parse_price_handles_blank_and_formatted_values():
    assert parse_price(None, "Original") is None
    assert parse_price("", "Original") is None
    assert parse_price("1,299.50", "Original") == 1299.5


def test_parse_price_rejects_invalid_and_negative_values():
    with pytest.raises(ValueError):
        parse_price("abc", "Original")
    with pytest.raises(ValueError):
        parse_price("-5", "Discounted")


def test_build_pricing_calculates_discount_badge():
    pricing = build_pricing(2000, 1500, "pkr")
    assert pricing["discount_percent"] == 25
    assert pricing["discount_badge"] == "25% OFF"
    assert pricing["currency"] == "PKR"
    assert pricing["original_price"] == 2000
    assert pricing["discounted_price"] == 1500


def test_build_pricing_without_discount():
    pricing = build_pricing(None, 1500, "USD")
    assert pricing["discount_badge"] is None
    assert pricing["original_price"] is None
    assert pricing["discounted_price"] == 1500


def test_build_pricing_rejects_discounted_not_lower():
    with pytest.raises(ValueError):
        build_pricing(1000, 1000, "PKR")
    with pytest.raises(ValueError):
        build_pricing(1000, 1200, "PKR")
