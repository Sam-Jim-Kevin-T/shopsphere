"""Protected customer dashboard, order history, and profile routes."""

from __future__ import annotations

import logging

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms.auth_forms import ProfileForm
from app.logging_config import log_event
from app.services.dashboard_service import get_dashboard_summary, invalidate_dashboard_cache
from app.services.order_service import get_user_order_by_number, get_user_orders

dashboard_bp = Blueprint("dashboard", __name__)
logger = logging.getLogger("shopsphere.dashboard")


@dashboard_bp.route("/dashboard")
@login_required
def index():
    """Render the customer dashboard overview."""
    force_refresh = request.args.get("refresh") == "1"
    summary = get_dashboard_summary(current_user.id, force_refresh=force_refresh)
    return render_template("dashboard/index.html", summary=summary)


@dashboard_bp.route("/api/dashboard/summary")
@login_required
def api_summary():
    """JSON endpoint returning dashboard summary metrics."""
    force_refresh = request.args.get("refresh") == "1"
    summary = get_dashboard_summary(current_user.id, force_refresh=force_refresh)
    return jsonify({"success": True, "summary": summary.to_dict()})


@dashboard_bp.route("/dashboard/orders")
@login_required
def orders():
    """Render the customer's full order history."""
    user_orders = get_user_orders(current_user.id)
    log_event(
        logger,
        logging.INFO,
        "order_history_viewed",
        "Customer viewed full order history.",
        user_id=current_user.id,
        order_count=len(user_orders),
    )
    return render_template("dashboard/orders.html", orders=user_orders)


@dashboard_bp.route("/dashboard/orders/<order_number>")
@login_required
def order_detail(order_number: str):
    """Render details for a specific customer order."""
    order = get_user_order_by_number(current_user.id, order_number)
    if order is None:
        abort(404)
    return render_template("dashboard/order_detail.html", order=order)


@dashboard_bp.route("/dashboard/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and update customer profile details."""
    form = ProfileForm()
    if form.validate_on_submit():
        current_user.name = (form.name.data or "").strip()
        current_user.phone = (form.phone.data or "").strip() or None
        current_user.address = (form.address.data or "").strip() or None
        current_user.city = (form.city.data or "").strip() or None
        current_user.postal_code = (form.postal_code.data or "").strip() or None
        db.session.commit()
        invalidate_dashboard_cache(current_user.id)
        log_event(
            logger,
            logging.INFO,
            "profile_updated",
            "Customer updated account profile details.",
            user_id=current_user.id,
        )
        flash("Your profile details have been saved.", "success")
        return redirect(url_for("dashboard.profile"))

    if not form.is_submitted():
        form.name.data = current_user.name
        form.phone.data = current_user.phone or ""
        form.address.data = current_user.address or ""
        form.city.data = current_user.city or ""
        form.postal_code.data = current_user.postal_code or ""

    return render_template("dashboard/profile.html", form=form)
