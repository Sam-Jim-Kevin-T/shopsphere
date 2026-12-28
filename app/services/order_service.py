"""Order creation and retrieval service."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from app.extensions import db
from app.logging_config import log_event
from app.models.cart import CartItem
from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.product import Product
from app.services.cart_service import get_cart_summary
from app.services.dashboard_service import invalidate_dashboard_cache
from app.services.payment_service import process_simulated_payment

logger = logging.getLogger("shopsphere.order")


@dataclass(frozen=True)
class OrderPlacementResult:
    """Result of placing an order from the active cart."""

    success: bool
    order: Order | None
    message: str


def generate_order_number() -> str:
    """Generate a unique human-readable ShopSphere order ID."""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6].upper()
    return f"SS-{date_part}-{suffix}"


def create_order_from_cart(
    *,
    user_id: int,
    shipping_name: str,
    shipping_phone: str,
    shipping_address: str,
    shipping_city: str,
    shipping_postal_code: str,
    payment_method: str,
    notes: str | None = None,
    upi_handle: str | None = None,
    card_number: str | None = None,
) -> OrderPlacementResult:
    """Validate cart, simulate payment, persist order/payment, and clear cart."""
    summary = get_cart_summary(user_id, log_calculation=True)
    if not summary.items:
        log_event(
            logger,
            logging.WARNING,
            "checkout_empty_cart",
            "Checkout attempted with an empty shopping cart.",
            user_id=user_id,
        )
        return OrderPlacementResult(
            success=False,
            order=None,
            message="Your bag is empty. Add products before checking out.",
        )

    order_number = generate_order_number()
    log_event(
        logger,
        logging.INFO,
        "checkout_requested",
        "Customer submitted checkout request.",
        user_id=user_id,
        order_number=order_number,
        item_count=summary.item_count,
        subtotal=float(summary.subtotal),
        tax_amount=float(summary.tax_amount),
        shipping_amount=float(summary.shipping_amount),
        total_amount=float(summary.total_amount),
        payment_method=payment_method.upper(),
    )

    payment_outcome = process_simulated_payment(
        order_number=order_number,
        user_id=user_id,
        method=payment_method,
        amount=summary.total_amount,
        upi_handle=upi_handle,
        card_number=card_number,
    )

    order = Order(
        order_number=order_number,
        user_id=user_id,
        status=payment_outcome.order_status,
        subtotal=summary.subtotal,
        tax_amount=summary.tax_amount,
        shipping_amount=summary.shipping_amount,
        total_amount=summary.total_amount,
        shipping_name=shipping_name.strip(),
        shipping_phone=shipping_phone.strip(),
        shipping_address=shipping_address.strip(),
        shipping_city=shipping_city.strip(),
        shipping_postal_code=shipping_postal_code.strip(),
        notes=(notes or "").strip() or None,
    )
    db.session.add(order)
    db.session.flush()

    for line in summary.items:
        db.session.add(
            OrderItem(
                order_id=order.id,
                product_id=line.product_id,
                product_name=line.name,
                product_sku=line.sku,
                image_filename=line.image_filename,
                quantity=line.quantity,
                unit_price=line.unit_price,
                line_total=line.line_total,
            )
        )
        product = db.session.get(Product, line.product_id)
        if product and product.stock_qty >= line.quantity:
            product.stock_qty -= line.quantity

    payment_record = Payment(
        order_id=order.id,
        user_id=user_id,
        transaction_ref=payment_outcome.transaction_ref,
        method=payment_outcome.method,
        amount=payment_outcome.amount,
        actual_status=payment_outcome.actual_status,
        displayed_status=payment_outcome.displayed_status,
        card_last4=payment_outcome.card_last4,
        upi_handle=payment_outcome.upi_handle,
        gateway_message=payment_outcome.gateway_message,
    )
    db.session.add(payment_record)
    CartItem.query.filter_by(user_id=user_id).delete()
    db.session.commit()

    # BUG-004 (intentional): Dashboard cache is only invalidated for COD orders.
    # For CARD and UPI orders, previously cached dashboard summaries stay stale
    # until the TTL expires or a manual refresh query parameter is supplied.
    cache_invalidated = False
    if payment_outcome.method == "COD":
        invalidate_dashboard_cache(user_id)
        cache_invalidated = True

    log_event(
        logger,
        logging.WARNING if not cache_invalidated else logging.INFO,
        "order_created",
        "Order persisted to PostgreSQL.",
        user_id=user_id,
        order_id=order.id,
        order_number=order.order_number,
        order_status=order.status,
        payment_method=payment_outcome.method,
        payment_actual_status=payment_outcome.actual_status,
        payment_displayed_status=payment_outcome.displayed_status,
        total_amount=float(order.total_amount),
        dashboard_cache_invalidated=cache_invalidated,
    )

    return OrderPlacementResult(
        success=True,
        order=order,
        message=f"Order {order.order_number} placed successfully.",
    )


def get_user_orders(user_id: int) -> list[Order]:
    """Return all orders belonging to a user, newest first."""
    return (
        Order.query.filter_by(user_id=user_id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .all()
    )


def get_user_order_by_number(user_id: int, order_number: str) -> Order | None:
    """Return a single order scoped to the owning user."""
    return Order.query.filter_by(user_id=user_id, order_number=order_number).first()
