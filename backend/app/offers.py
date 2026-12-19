from typing import Any, Dict, Optional


def parse_price(value: Optional[str], field_name: str) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        amount = float(text)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc
    if amount != amount or amount in (float("inf"), float("-inf")):
        raise ValueError(f"{field_name} must be a valid number.")
    if amount < 0:
        raise ValueError(f"{field_name} cannot be negative.")
    return amount


def build_pricing(
    original_price: Optional[float],
    discounted_price: Optional[float],
    currency: str = "PKR",
) -> Dict[str, Any]:
    if (
        original_price is not None
        and discounted_price is not None
        and original_price > 0
        and discounted_price >= original_price
    ):
        raise ValueError("Discounted price must be lower than the original price.")

    discount_badge = None
    discount_percent = None
    if (
        original_price is not None
        and discounted_price is not None
        and original_price > 0
        and discounted_price < original_price
    ):
        discount_percent = int(round(((original_price - discounted_price) / original_price) * 100))
        if discount_percent > 0:
            discount_badge = f"{discount_percent}% OFF"

    return {
        "currency": (currency or "PKR").strip().upper() or "PKR",
        "original_price": original_price,
        "discounted_price": discounted_price,
        "discount_percent": discount_percent,
        "discount_badge": discount_badge,
    }
