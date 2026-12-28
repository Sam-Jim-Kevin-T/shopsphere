"""Simulated payment processing service for ShopSphere.

No real payment gateway or financial transaction is performed.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from decimal import Decimal

from app.logging_config import log_event

logger = logging.getLogger("shopsphere.payment")

_UPI_HIGH_VALUE_THRESHOLD = Decimal("5000.00")


@dataclass(frozen=True)
class SimulatedPaymentOutcome:
    """Result of processing a simulated payment."""

    transaction_ref: str
    method: str
    amount: Decimal
    actual_status: str
    displayed_status: str
    order_status: str
    card_last4: str | None
    upi_handle: str | None
    gateway_message: str
    mapper_rule: str


def _map_gateway_status_to_display(
    method: str,
    amount: Decimal,
    actual_status: str,
) -> tuple[str, str, str]:
    """Translate raw simulated gateway status into customer-facing payment/order state.

    BUG-003 (intentional): For completed UPI payments of INR 5,000 or more,
    the reconciliation mapping erroneously places the displayed payment status
    and order status into PENDING / PAYMENT_PENDING even though the simulated
    payment gateway succeeded and `actual_status` is stored as COMPLETED.
    """
    if method == "UPI" and amount >= _UPI_HIGH_VALUE_THRESHOLD and actual_status == "COMPLETED":
        return "PENDING", "PAYMENT_PENDING", "upi_high_value_hold"

    if method == "COD":
        return "PENDING_COD", "CONFIRMED", "cod_pay_on_delivery"

    if actual_status == "COMPLETED":
        return "COMPLETED", "CONFIRMED", "standard_completed"

    return "FAILED", "PAYMENT_FAILED", "standard_failed"


def process_simulated_payment(
    *,
    order_number: str,
    user_id: int,
    method: str,
    amount: Decimal,
    upi_handle: str | None = None,
    card_number: str | None = None,
) -> SimulatedPaymentOutcome:
    """Simulate a UPI, Card, or Cash-on-Delivery payment."""
    normalized_method = method.strip().upper()
    prefix = f"SIM-{normalized_method}"
    transaction_ref = f"{prefix}-{uuid.uuid4().hex[:10].upper()}"

    card_last4: str | None = None
    cleaned_upi: str | None = None

    if normalized_method == "CARD":
        digits = "".join(ch for ch in (card_number or "") if ch.isdigit())
        card_last4 = digits[-4:] if len(digits) >= 4 else "0000"
        actual_status = "COMPLETED"
        gateway_message = "Simulated card authorization approved."
    elif normalized_method == "UPI":
        cleaned_upi = (upi_handle or "").strip().lower() or None
        actual_status = "COMPLETED"
        gateway_message = "Simulated UPI collect request settled."
    else:
        normalized_method = "COD"
        actual_status = "PENDING_COD"
        gateway_message = "Cash on delivery scheduled for doorstep collection."

    displayed_status, order_status, mapper_rule = _map_gateway_status_to_display(
        normalized_method,
        amount,
        actual_status,
    )

    mismatch = actual_status != displayed_status
    log_event(
        logger,
        logging.WARNING if mismatch else logging.INFO,
        "payment_simulated",
        "Simulated payment processed.",
        order_number=order_number,
        user_id=user_id,
        transaction_ref=transaction_ref,
        payment_method=normalized_method,
        amount=float(amount),
        gateway_status=actual_status,
        mapped_display_status=displayed_status,
        resulting_order_status=order_status,
        mapper_rule=mapper_rule,
        status_mismatch=mismatch,
    )

    return SimulatedPaymentOutcome(
        transaction_ref=transaction_ref,
        method=normalized_method,
        amount=amount,
        actual_status=actual_status,
        displayed_status=displayed_status,
        order_status=order_status,
        card_last4=card_last4,
        upi_handle=cleaned_upi,
        gateway_message=gateway_message,
        mapper_rule=mapper_rule,
    )
