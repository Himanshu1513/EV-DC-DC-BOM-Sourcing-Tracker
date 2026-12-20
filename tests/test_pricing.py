import pytest

from ev_bom.pricing import landed_unit_cost, order_quantity, unit_price_for


def test_order_qty_raised_to_moq():
    assert order_quantity(3, 10) == 10


def test_order_qty_rounded_to_multiple():
    assert order_quantity(101, 100, 100) == 200
    assert order_quantity(240, 50, 50) == 250


def test_zero_requirement_buys_nothing():
    assert order_quantity(0, 10) == 0


def test_price_break_tiers():
    breaks = [(1, 10.0), (10, 8.0), (100, 6.0)]
    assert unit_price_for(5, breaks) == 10.0
    assert unit_price_for(10, breaks) == 8.0
    assert unit_price_for(250, breaks) == 6.0


def test_price_breaks_required():
    with pytest.raises(ValueError):
        unit_price_for(5, [])


def test_landed_cost_formula():
    # 100 + 4 % freight = 104 CIF, + 10 % duty = 114.4
    assert landed_unit_cost(100, 0.04, 0.10) == pytest.approx(114.4)


def test_landed_cost_rejects_negative_price():
    with pytest.raises(ValueError):
        landed_unit_cost(-1, 0, 0)
