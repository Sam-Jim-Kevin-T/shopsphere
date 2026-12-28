"""Checkout and simulated payment form."""

from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import RadioField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, ValidationError


class CheckoutForm(FlaskForm):
    """Customer checkout details and simulated payment selection."""

    shipping_name = StringField(
        "Recipient Full Name",
        validators=[
            DataRequired(message="Please enter the recipient's name."),
            Length(min=2, max=120),
        ],
    )
    shipping_phone = StringField(
        "Contact Phone",
        validators=[
            DataRequired(message="Please enter a contact phone number."),
            Length(min=7, max=30),
        ],
    )
    shipping_address = TextAreaField(
        "Delivery Address",
        validators=[
            DataRequired(message="Please enter your street delivery address."),
            Length(min=5, max=500),
        ],
    )
    shipping_city = StringField(
        "City",
        validators=[
            DataRequired(message="Please enter your city."),
            Length(min=2, max=100),
        ],
    )
    shipping_postal_code = StringField(
        "Postal / PIN Code",
        validators=[
            DataRequired(message="Please enter your postal code."),
            Length(min=4, max=20),
        ],
    )
    notes = StringField(
        "Delivery Instructions (Optional)",
        validators=[Optional(), Length(max=300)],
    )

    payment_method = RadioField(
        "Payment Method",
        choices=[
            ("UPI", "UPI Instant Pay (Simulated)"),
            ("CARD", "Credit / Debit Card (Simulated)"),
            ("COD", "Cash on Delivery"),
        ],
        default="CARD",
        validators=[DataRequired(message="Please select a payment method.")],
    )

    upi_handle = StringField(
        "UPI ID",
        validators=[Optional(), Length(max=120)],
    )
    card_holder = StringField(
        "Name on Card",
        validators=[Optional(), Length(max=120)],
    )
    card_number = StringField(
        "Simulated Card Number",
        validators=[Optional(), Length(max=24)],
    )
    card_expiry = StringField(
        "Expiry (MM/YY)",
        validators=[Optional(), Length(max=7)],
    )
    card_cvv = StringField(
        "CVV",
        validators=[Optional(), Length(max=4)],
    )
    submit = SubmitField("Place Order")

    def validate(self, extra_validators=None) -> bool:
        if not super().validate(extra_validators=extra_validators):
            return False

        method = (self.payment_method.data or "").upper()
        if method == "UPI":
            handle = (self.upi_handle.data or "").strip()
            if not handle or "@" not in handle:
                self.upi_handle.errors.append("Enter a valid simulated UPI ID (e.g., name@upi).")
                return False
        elif method == "CARD":
            digits = "".join(ch for ch in (self.card_number.data or "") if ch.isdigit())
            if len(digits) < 12 or len(digits) > 19:
                self.card_number.errors.append("Enter a valid simulated card number (12–19 digits).")
                return False
            if not (self.card_holder.data or "").strip():
                self.card_holder.errors.append("Enter the name on the simulated card.")
                return False
            if not (self.card_expiry.data or "").strip():
                self.card_expiry.errors.append("Enter a simulated expiry date (MM/YY).")
                return False
        return True
