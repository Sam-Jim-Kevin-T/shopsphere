"""Simulated payment transaction model."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint

from app.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Payment(db.Model):
    """Simulated payment record stored separately from customer-facing order status."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_payments_amount_non_negative"),
        CheckConstraint(
            "method IN ('UPI', 'CARD', 'COD')",
            name="ck_payments_method_valid",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    transaction_ref = db.Column(db.String(64), nullable=False, unique=True, index=True)
    method = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)

    # Actual result returned by the simulated payment processor.
    actual_status = db.Column(db.String(30), nullable=False)
    # Status mapped and displayed to the customer UI.
    displayed_status = db.Column(db.String(30), nullable=False)

    card_last4 = db.Column(db.String(4), nullable=True)
    upi_handle = db.Column(db.String(120), nullable=True)
    gateway_message = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    order = db.relationship("Order", back_populates="payment")
    user = db.relationship("User", back_populates="payments")

    def __repr__(self) -> str:
        return (
            f"<Payment ref={self.transaction_ref!r} method={self.method!r} "
            f"actual={self.actual_status!r} displayed={self.displayed_status!r}>"
        )
