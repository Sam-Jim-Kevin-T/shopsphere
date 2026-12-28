"""Checkout and order confirmation routes."""

from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.forms.checkout_forms import CheckoutForm
from app.services.cart_service import get_cart_summary
from app.services.order_service import create_order_from_cart, get_user_order_by_number

checkout_bp = Blueprint("checkout", __name__)


@checkout_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """Display checkout form and process simulated order placement."""
    cart_summary = get_cart_summary(current_user.id, log_calculation=True)
    if not cart_summary.items:
        flash("Your bag is empty. Add products before proceeding to checkout.", "warning")
        return redirect(url_for("main.products"))

    form = CheckoutForm()
    if form.validate_on_submit():
        result = create_order_from_cart(
            user_id=current_user.id,
            shipping_name=form.shipping_name.data or "",
            shipping_phone=form.shipping_phone.data or "",
            shipping_address=form.shipping_address.data or "",
            shipping_city=form.shipping_city.data or "",
            shipping_postal_code=form.shipping_postal_code.data or "",
            payment_method=form.payment_method.data or "CARD",
            notes=form.notes.data,
            upi_handle=form.upi_handle.data,
            card_number=form.card_number.data,
        )
        if result.success and result.order is not None:
            flash(result.message, "success")
            return redirect(
                url_for("checkout.confirmation", order_number=result.order.order_number)
            )
        flash(result.message, "danger")
        return redirect(url_for("cart.view_cart"))

    if not form.is_submitted():
        form.shipping_name.data = current_user.name
        form.shipping_phone.data = current_user.phone or ""
        form.shipping_address.data = current_user.address or ""
        form.shipping_city.data = current_user.city or ""
        form.shipping_postal_code.data = current_user.postal_code or ""

    return render_template("checkout/checkout.html", form=form, cart=cart_summary)


@checkout_bp.route("/orders/<order_number>/confirmation")
@login_required
def confirmation(order_number: str):
    """Show confirmation receipt for a newly placed order."""
    order = get_user_order_by_number(current_user.id, order_number)
    if order is None:
        abort(404)
    return render_template("checkout/confirmation.html", order=order)
