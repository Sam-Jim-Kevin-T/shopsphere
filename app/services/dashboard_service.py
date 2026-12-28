"""User dashboard analytics and summary cache service."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from decimal import Decimal

from flask import current_app

from app.logging_config import log_event
from app.models.order import Order

logger = logging.getLogger("shopsphere.dashboard")

_cache_lock = threading.Lock()
_dashboard_cache: dict[int, tuple[float, dict]] = {}


@dataclass(frozen=True)
class DashboardSummary:
    """Aggregated customer dashboard metrics and recent orders."""

    total_orders: int
    total_spending: Decimal
    pending_orders: int
    completed_orders: int
    recent_orders: list[dict]
    from_cache: bool
    cache_age_seconds: float

    def to_dict(self) -> dict:
        return {
            "total_orders": self.total_orders,
            "total_spending": float(self.total_spending),
            "pending_orders": self.pending_orders,
            "completed_orders": self.completed_orders,
            "recent_orders": self.recent_orders,
            "from_cache": self.from_cache,
            "cache_age_seconds": round(self.cache_age_seconds, 2),
        }


def invalidate_dashboard_cache(user_id: int | None = None) -> None:
    """Evict cached dashboard metrics for one user or all users."""
    with _cache_lock:
        if user_id is None:
            _dashboard_cache.clear()
        else:
            _dashboard_cache.pop(user_id, None)

    log_event(
        logger,
        logging.INFO,
        "dashboard_cache_invalidated",
        "Dashboard summary cache evicted.",
        target_user_id=user_id,
    )


def get_dashboard_summary(user_id: int, *, force_refresh: bool = False) -> DashboardSummary:
    """Retrieve dashboard metrics for a user, using an in-memory TTL cache."""
    ttl_seconds = float(current_app.config.get("DASHBOARD_CACHE_TTL_SECONDS", 300))
    now = time.monotonic()

    if not force_refresh:
        with _cache_lock:
            cached_entry = _dashboard_cache.get(user_id)
        if cached_entry is not None:
            cached_at, payload = cached_entry
            age = now - cached_at
            if age < ttl_seconds:
                log_event(
                    logger,
                    logging.INFO,
                    "dashboard_data_retrieved",
                    "Dashboard summary served from in-memory cache.",
                    user_id=user_id,
                    cache_hit=True,
                    cache_age_seconds=round(age, 2),
                    order_count=payload["total_orders"],
                    total_spending=float(payload["total_spending"]),
                )
                return DashboardSummary(
                    total_orders=payload["total_orders"],
                    total_spending=payload["total_spending"],
                    pending_orders=payload["pending_orders"],
                    completed_orders=payload["completed_orders"],
                    recent_orders=payload["recent_orders"],
                    from_cache=True,
                    cache_age_seconds=age,
                )

    orders = (
        Order.query.filter_by(user_id=user_id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .all()
    )

    total_orders = len(orders)
    total_spending = sum((order.total_amount for order in orders), Decimal("0.00"))
    pending_orders = sum(
        1 for order in orders if order.status in {"PAYMENT_PENDING", "PENDING", "PROCESSING"}
    )
    completed_orders = sum(1 for order in orders if order.status in {"CONFIRMED", "DELIVERED"})

    recent_orders = [
        {
            "order_number": order.order_number,
            "status": order.status,
            "total_amount": float(order.total_amount),
            "item_count": order.item_count,
            "created_at": order.created_at.strftime("%d %b %Y, %I:%M %p"),
            "payment_method": order.payment.method if order.payment else "N/A",
            "payment_status": order.payment.displayed_status if order.payment else "UNKNOWN",
        }
        for order in orders[:5]
    ]

    payload = {
        "total_orders": total_orders,
        "total_spending": total_spending,
        "pending_orders": pending_orders,
        "completed_orders": completed_orders,
        "recent_orders": recent_orders,
    }

    with _cache_lock:
        _dashboard_cache[user_id] = (now, payload)

    log_event(
        logger,
        logging.INFO,
        "dashboard_data_retrieved",
        "Dashboard summary loaded from PostgreSQL and cached.",
        user_id=user_id,
        cache_hit=False,
        cache_age_seconds=0.0,
        order_count=total_orders,
        total_spending=float(total_spending),
    )

    return DashboardSummary(
        total_orders=total_orders,
        total_spending=total_spending,
        pending_orders=pending_orders,
        completed_orders=completed_orders,
        recent_orders=recent_orders,
        from_cache=False,
        cache_age_seconds=0.0,
    )
