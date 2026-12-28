"""Shopping cart view and dynamic JSON API routes."""

from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from app.services.cart_service import (
    add_item_to_cart,
    clear_cart,
    get_cart_summary,
    remove_cart_item,
    update_cart_item_quantity,
)

cart_bp = Blueprint("cart", __name__)


@cart_bp.route("/cart")
@login_required
def view_cart():
    """Render the interactive shopping bag page."""
    summary = get_cart_summary(current_user.id, log_calculation=True)
    return render_template("cart/view.html", cart=summary)


@cart_bp.route("/api/cart", methods=["GET"])
@login_required
def api_get_cart():
    """Return the authenticated user's cart summary as JSON."""
    summary = get_cart_summary(current_user.id, log_calculation=True)
    return jsonify({"success": True, "cart": summary.to_dict()})


@cart_bp.route("/api/cart/add", methods=["POST"])
@login_required
def api_add_to_cart():
    """Add a product quantity to the authenticated user's cart."""
    payload = request.get_json(silent=True) or {}
    try:
        product_id = int(payload.get("product_id"))
        quantity = int(payload.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid product or quantity."}), 400

    success, message, summary = add_item_to_cart(current_user.id, product_id, quantity)
    status_code = 200 if success else 400
    return jsonify({"success": success, "message": message, "cart": summary.to_dict()}), status_code


@cart_bp.route("/api/cart/update", methods=["POST"])
@login_required
def api_update_cart():
    """Update the quantity of a line item in the user's cart."""
    payload = request.get_json(silent=True) or {}
    try:
        product_id = int(payload.get("product_id"))
        quantity = int(payload.get("quantity"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid product or quantity."}), 400

    success, message, summary = update_cart_item_quantity(current_user.id, product_id, quantity)
    status_code = 200 if success else 400
    return jsonify({"success": success, "message": message, "cart": summary.to_dict()}), status_code


@cart_bp.route("/api/cart/remove", methods=["POST"])
@login_required
def api_remove_from_cart():
    """Remove a line item from the user's cart."""
    payload = request.get_json(silent=True) or {}
    try:
        product_id = int(payload.get("product_id"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid product identifier."}), 400

    success, message, summary = remove_cart_item(current_user.id, product_id)
    status_code = 200 if success else 404
    return jsonify({"success": success, "message": message, "cart": summary.to_dict()}), status_code


@cart_bp.route("/api/cart/clear", methods=["POST"])
@login_required
def api_clear_cart():
    """Clear all items from the user's cart."""
    clear_cart(current_user.id)
    summary = get_cart_summary(current_user.id)
    return jsonify({"success": True, "message": "Your bag has been cleared.", "cart": summary.to_dict()})
