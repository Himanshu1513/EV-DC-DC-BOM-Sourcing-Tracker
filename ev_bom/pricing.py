"""Order quantity, price breaks and landed cost.

Rules follow common distributor practice (also used by EEZ BOM Checker, MIT):
order quantity is at least the MOQ and a whole multiple of the order multiple,
and the unit price is the price-break tier reached by the order quantity.
"""
from __future__ import annotations

import math


def order_quantity(required: float, moq: float, multiple: float = 1) -> int:
    if required <= 0:
        return 0
    multiple = max(int(multiple or 1), 1)
    qty = max(math.ceil(required), int(moq or 1))
    return int(math.ceil(qty / multiple) * multiple)


def unit_price_for(order_qty: int, breaks: list[tuple[float, float]]) -> float:
    """Price of the highest break whose quantity is <= order_qty."""
    if not breaks:
        raise ValueError("No price breaks supplied")
    tiers = sorted(breaks)
    price = tiers[0][1]
    for qty, p in tiers:
        if order_qty >= qty:
            price = p
    return float(price)


def landed_unit_cost(unit_price: float, freight_pct: float, duty_pct: float) -> float:
    """Unit price + freight, then customs duty on the freight-inclusive (CIF) value."""
    if unit_price < 0:
        raise ValueError("unit_price must be non-negative")
    cif = unit_price * (1 + freight_pct)
    return cif * (1 + duty_pct)
