"""Tests for shopping cart CRUD, pricing calculations, and BUG-002."""

from __future__ import annotations

from decimal import Decimal

from app.services.cart_service import (
    add_item_to_cart,
    get_cart_summary,
    remove_cart_item,
    update_cart_item_quantity,
)
from tests.conftest import login_as


def test_cart_normal_totals_for_quantity_one_and_two(app, priya, candle):
    with app.app_context():
        ok, _, summary1 = add_item_to_cart(priya.id, candle.id, 1)
        assert ok is True
        assert summary1.subtotal == Decimal("1699.00")
        assert summary1.tax_amount == Decimal("135.92")
        assert summary1.shipping_amount == Decimal("149.00")
        assert summary1.total_amount == Decimal("1983.92")

        ok, _, summary2 = update_cart_item_quantity(priya.id, candle.id, 2)
        assert ok is True
        assert summary2.subtotal == Decimal("3398.00")
        assert summary2.tax_amount == Decimal("271.84")
        assert summary2.shipping_amount == Decimal("0.00")
        assert summary2.total_amount == Decimal("3669.84")


def test_cart_remove_item(app, priya, candle):
    with app.app_context():
        add_item_to_cart(priya.id, candle.id, 1)
        ok, _, summary = remove_cart_item(priya.id, candle.id)
        assert ok is True
        assert summary.item_count == 0
        assert summary.total_amount == Decimal("0.00")


def test_cart_api_lifecycle(client, candle):
    login_as(client, "priya.nair@shopsphere.local", "PriyaDemo#2026")
    resp = client.post("/api/cart/add", json={"product_id": candle.id, "quantity": 1})
    assert resp.status_code == 200
    assert resp.get_json()["cart"]["item_count"] == 1

    get_resp = client.get("/api/cart")
    assert get_resp.status_code == 200
    assert get_resp.get_json()["cart"]["subtotal"] == 1699.0


def test_bug_002_incorrect_cart_total_for_quantity_three_or_more(app, priya, candle):
    """BUG-002: Quantity >= 3 charges (quantity + 1) units instead of quantity."""
    with app.app_context():
        add_item_to_cart(priya.id, candle.id, 3)
        summary = get_cart_summary(priya.id, log_calculation=True)

        expected_correct_subtotal = Decimal("1699.00") * 3  # 5097.00
        buggy_inflated_subtotal = Decimal("1699.00") * 4    # 6796.00

        assert summary.item_count == 3
        assert summary.subtotal != expected_correct_subtotal
        assert summary.subtotal == buggy_inflated_subtotal
        assert summary.tax_amount == Decimal("543.68")
        assert summary.total_amount == Decimal("7339.68")
