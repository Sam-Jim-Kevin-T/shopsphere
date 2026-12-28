"""ShopSphere Flask application factory."""

from __future__ import annotations

import logging
from decimal import Decimal

from flask import Flask
from flask_login import current_user

from app.extensions import csrf, db, login_manager, migrate
from app.logging_config import configure_logging, log_event
from config import CONFIG_MAP


def create_app(config_name: str = "development") -> Flask:
    """Create and configure the ShopSphere Flask application."""
    app = Flask(__name__, instance_relative_config=False)
    config_cls = CONFIG_MAP.get(config_name, CONFIG_MAP["development"])
    app.config.from_object(config_cls)

    configure_logging(app)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    from app import models  # noqa: F401
    from app.models.user import User
    from app.services.cart_service import get_cart_item_count
    from app.services.catalog_service import get_all_categories

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @app.template_filter("currency")
    def format_currency(value: Decimal | float | int | None) -> str:
        symbol = app.config.get("CURRENCY_SYMBOL", "₹")
        if value is None:
            return f"{symbol}0.00"
        amount = Decimal(str(value))
        return f"{symbol}{amount:,.2f}"

    @app.template_filter("status_label")
    def status_label(raw_status: str | None) -> str:
        labels = {
            "CONFIRMED": "Confirmed",
            "PAYMENT_PENDING": "Payment Pending",
            "PAYMENT_FAILED": "Payment Failed",
            "PROCESSING": "Processing",
            "DELIVERED": "Delivered",
            "COMPLETED": "Paid",
            "PENDING": "Pending",
            "PENDING_COD": "Pay on Delivery",
            "FAILED": "Failed",
            "CANCELLED": "Cancelled",
        }
        return labels.get((raw_status or "").upper(), (raw_status or "Unknown").replace("_", " ").title())

    @app.template_filter("status_badge_class")
    def status_badge_class(raw_status: str | None) -> str:
        classes = {
            "CONFIRMED": "ss-badge-success",
            "DELIVERED": "ss-badge-success",
            "COMPLETED": "ss-badge-success",
            "PAYMENT_PENDING": "ss-badge-warning",
            "PENDING": "ss-badge-warning",
            "PENDING_COD": "ss-badge-neutral",
            "PROCESSING": "ss-badge-neutral",
            "PAYMENT_FAILED": "ss-badge-danger",
            "FAILED": "ss-badge-danger",
            "CANCELLED": "ss-badge-danger",
        }
        return classes.get((raw_status or "").upper(), "ss-badge-neutral")

    @app.context_processor
    def inject_global_context() -> dict:
        try:
            nav_categories = get_all_categories()
        except Exception:
            nav_categories = []

        cart_count = 0
        if current_user.is_authenticated:
            try:
                cart_count = get_cart_item_count(current_user.id)
            except Exception:
                cart_count = 0

        return {
            "nav_categories": nav_categories,
            "nav_cart_count": cart_count,
            "currency_symbol": app.config.get("CURRENCY_SYMBOL", "₹"),
            "free_shipping_threshold": app.config.get("FREE_SHIPPING_THRESHOLD", 3000.00),
            "tax_rate_percent": int(round(app.config.get("TAX_RATE", 0.08) * 100)),
        }

    from app.routes.auth import auth_bp
    from app.routes.cart import cart_bp
    from app.routes.checkout import checkout_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.errors import register_error_handlers
    from app.routes.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(checkout_bp)
    app.register_blueprint(dashboard_bp)
    register_error_handlers(app)

    logger = logging.getLogger("shopsphere.app")
    log_event(
        logger,
        logging.INFO,
        "app_initialized",
        "ShopSphere application initialized.",
        config_name=config_name,
        log_dir=str(app.config["LOG_DIR"]),
    )

    return app
