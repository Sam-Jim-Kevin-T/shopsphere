"""Tests for user dashboard metrics, caching behaviour, and BUG-004."""

from __future__ import annotations

from app.services.cart_service import add_item_to_cart
from app.services.dashboard_service import get_dashboard_summary
from app.services.order_service import create_order_from_cart
from tests.conftest import login_as


def test_dashboard_updates_immediately_after_cod_order(app, priya, wallet):
    with app.app_context():
        before = get_dashboard_summary(priya.id)
        assert before.total_orders == 1

        add_item_to_cart(priya.id, wallet.id, 1)
        result = create_order_from_cart(
            user_id=priya.id,
            shipping_name=priya.name,
            shipping_phone=priya.phone,
            shipping_address=priya.address,
            shipping_city=priya.city,
            shipping_postal_code=priya.postal_code,
            payment_method="COD",
        )
        assert result.success is True

        after = get_dashboard_summary(priya.id)
        assert after.from_cache is False
        assert after.total_orders == 2


def test_bug_004_stale_dashboard_after_card_order_with_warm_cache(client, app, priya, wallet):
    """BUG-004: Placing a CARD order skips dashboard cache invalidation."""
    with app.app_context():
        initial = get_dashboard_summary(priya.id)
        assert initial.total_orders == 1
        assert initial.from_cache is False

        add_item_to_cart(priya.id, wallet.id, 1)
        result = create_order_from_cart(
            user_id=priya.id,
            shipping_name=priya.name,
            shipping_phone=priya.phone,
            shipping_address=priya.address,
            shipping_city=priya.city,
            shipping_postal_code=priya.postal_code,
            payment_method="CARD",
            card_number="4111 1111 1111 4242",
        )
        assert result.success is True

        stale = get_dashboard_summary(priya.id)
        assert stale.from_cache is True
        assert stale.total_orders == 1  # Stale!

        refreshed = get_dashboard_summary(priya.id, force_refresh=True)
        assert refreshed.from_cache is False
        assert refreshed.total_orders == 2  # True PostgreSQL count

    login_as(client, "priya.nair@shopsphere.local", "PriyaDemo#2026")
    api_summary = client.get("/api/dashboard/summary")
    assert api_summary.status_code == 200
    assert api_summary.get_json()["summary"]["total_orders"] == 2
