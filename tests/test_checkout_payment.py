"""Tests for checkout flow, simulated payments, and BUG-003."""

from __future__ import annotations

from app.models import Order, Payment
from app.services.cart_service import add_item_to_cart
from app.services.order_service import create_order_from_cart


def test_card_payment_order_confirmed_and_paid(app, priya, speaker):
    with app.app_context():
        add_item_to_cart(priya.id, speaker.id, 1)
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
        order = Order.query.filter_by(order_number=result.order.order_number).first()
        payment = Payment.query.filter_by(order_id=order.id).first()

        assert order.status == "CONFIRMED"
        assert payment.actual_status == "COMPLETED"
        assert payment.displayed_status == "COMPLETED"
        assert payment.card_last4 == "4242"


def test_cod_payment_order_confirmed(app, priya, wallet):
    with app.app_context():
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
        assert result.order.status == "CONFIRMED"
        assert result.order.payment.actual_status == "PENDING_COD"
        assert result.order.payment.displayed_status == "PENDING_COD"


def test_low_value_upi_payment_succeeds_consistently(app, priya, candle):
    """UPI below INR 5,000 maps consistently to COMPLETED / CONFIRMED."""
    with app.app_context():
        add_item_to_cart(priya.id, candle.id, 1)
        result = create_order_from_cart(
            user_id=priya.id,
            shipping_name=priya.name,
            shipping_phone=priya.phone,
            shipping_address=priya.address,
            shipping_city=priya.city,
            shipping_postal_code=priya.postal_code,
            payment_method="UPI",
            upi_handle="priya.demo@upi",
        )
        assert result.success is True
        assert result.order.total_amount < 5000
        assert result.order.status == "CONFIRMED"
        assert result.order.payment.actual_status == "COMPLETED"
        assert result.order.payment.displayed_status == "COMPLETED"


def test_bug_003_high_value_upi_payment_status_inconsistency(app, priya, speaker):
    """BUG-003: Completed UPI payments >= INR 5,000 display as PENDING / PAYMENT_PENDING."""
    with app.app_context():
        add_item_to_cart(priya.id, speaker.id, 1)
        result = create_order_from_cart(
            user_id=priya.id,
            shipping_name=priya.name,
            shipping_phone=priya.phone,
            shipping_address=priya.address,
            shipping_city=priya.city,
            shipping_postal_code=priya.postal_code,
            payment_method="UPI",
            upi_handle="priya.demo@upi",
        )
        assert result.success is True
        payment = Payment.query.filter_by(order_id=result.order.id).first()

        assert result.order.total_amount >= 5000
        assert payment.actual_status == "COMPLETED"
        assert payment.displayed_status == "PENDING"
        assert result.order.status == "PAYMENT_PENDING"
