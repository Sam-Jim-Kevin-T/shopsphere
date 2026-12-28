"""Shopping cart persistence and pricing calculation service."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from flask import current_app

from app.extensions import db
from app.logging_config import log_event
from app.models.cart import CartItem
from app.models.product import Product

logger = logging.getLogger("shopsphere.cart")

TWO_PLACES = Decimal("0.01")


def _money(value: Decimal | float | int) -> Decimal:
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class CartLineSummary:
    """Computed line item returned to templates and JSON APIs."""

    cart_item_id: int
    product_id: int
    slug: str
    sku: str
    name: str
    brand: str
    category_name: str
    image_filename: str
    stock_qty: int
    unit_price: Decimal
    quantity: int
    line_total: Decimal

    def to_dict(self) -> dict:
        return {
            "cart_item_id": self.cart_item_id,
            "product_id": self.product_id,
            "slug": self.slug,
            "sku": self.sku,
            "name": self.name,
            "brand": self.brand,
            "category_name": self.category_name,
            "image_filename": self.image_filename,
            "stock_qty": self.stock_qty,
            "unit_price": float(self.unit_price),
            "quantity": self.quantity,
            "line_total": float(self.line_total),
        }


@dataclass(frozen=True)
class CartSummary:
    """Aggregated cart totals and line items."""

    items: list[CartLineSummary]
    item_count: int
    subtotal: Decimal
    tax_rate: Decimal
    tax_amount: Decimal
    shipping_amount: Decimal
    total_amount: Decimal
    free_shipping_threshold: Decimal

    def to_dict(self) -> dict:
        return {
            "items": [item.to_dict() for item in self.items],
            "item_count": self.item_count,
            "subtotal": float(self.subtotal),
            "tax_rate": float(self.tax_rate),
            "tax_amount": float(self.tax_amount),
            "shipping_amount": float(self.shipping_amount),
            "total_amount": float(self.total_amount),
            "free_shipping_threshold": float(self.free_shipping_threshold),
        }


def _compute_line_total(unit_price: Decimal, quantity: int) -> tuple[Decimal, str]:
    """Calculate the extended price for a single cart line.

    BUG-002 (intentional): For quantities of 3 or more, the bulk-tier pricing
    branch adds an extra unit (`quantity + 1`) instead of multiplying by `quantity`,
    inflating line total, subtotal, tax, and grand total.
    """
    if quantity >= 3:
        return _money(unit_price * (quantity + 1)), "bulk_tier_adjusted"
    return _money(unit_price * quantity), "standard_unit_multiply"


def get_cart_summary(user_id: int, *, log_calculation: bool = False) -> CartSummary:
    """Load a user's persistent cart and compute subtotal, tax, shipping, and total."""
    cart_rows = (
        CartItem.query.filter_by(user_id=user_id)
        .join(Product)
        .order_by(CartItem.created_at.asc(), CartItem.id.asc())
        .all()
    )

    tax_rate = Decimal(str(current_app.config["TAX_RATE"]))
    flat_shipping = _money(current_app.config["FLAT_SHIPPING_FEE"])
    free_shipping_threshold = _money(current_app.config["FREE_SHIPPING_THRESHOLD"])

    lines: list[CartLineSummary] = []
    line_diagnostics: list[dict] = []
    subtotal = Decimal("0.00")
    total_qty = 0

    for row in cart_rows:
        product = row.product
        unit_price = _money(product.price)
        line_total, branch = _compute_line_total(unit_price, row.quantity)
        subtotal += line_total
        total_qty += row.quantity

        lines.append(
            CartLineSummary(
                cart_item_id=row.id,
                product_id=product.id,
                slug=product.slug,
                sku=product.sku,
                name=product.name,
                brand=product.brand,
                category_name=product.category.name,
                image_filename=product.image_filename,
                stock_qty=product.stock_qty,
                unit_price=unit_price,
                quantity=row.quantity,
                line_total=line_total,
            )
        )
        line_diagnostics.append(
            {
                "sku": product.sku,
                "quantity": row.quantity,
                "unit_price": float(unit_price),
                "computed_line_total": float(line_total),
                "pricing_branch": branch,
            }
        )

    subtotal = _money(subtotal)
    tax_amount = _money(subtotal * tax_rate)
    if subtotal == Decimal("0.00"):
        shipping_amount = Decimal("0.00")
    elif subtotal >= free_shipping_threshold:
        shipping_amount = Decimal("0.00")
    else:
        shipping_amount = flat_shipping

    total_amount = _money(subtotal + tax_amount + shipping_amount)

    if log_calculation:
        has_bulk_branch = any(d["pricing_branch"] == "bulk_tier_adjusted" for d in line_diagnostics)
        log_event(
            logger,
            logging.WARNING if has_bulk_branch else logging.INFO,
            "cart_totals_calculated",
            "Shopping cart totals calculated.",
            user_id=user_id,
            item_count=total_qty,
            line_count=len(lines),
            subtotal=float(subtotal),
            tax_amount=float(tax_amount),
            shipping_amount=float(shipping_amount),
            total_amount=float(total_amount),
            lines=line_diagnostics,
        )

    return CartSummary(
        items=lines,
        item_count=total_qty,
        subtotal=subtotal,
        tax_rate=tax_rate,
        tax_amount=tax_amount,
        shipping_amount=shipping_amount,
        total_amount=total_amount,
        free_shipping_threshold=free_shipping_threshold,
    )


def get_cart_item_count(user_id: int) -> int:
    """Return total quantity of items in a user's cart."""
    total = (
        db.session.query(db.func.coalesce(db.func.sum(CartItem.quantity), 0))
        .filter(CartItem.user_id == user_id)
        .scalar()
    )
    return int(total or 0)


def add_item_to_cart(user_id: int, product_id: int, quantity: int = 1) -> tuple[bool, str, CartSummary]:
    """Add a product to the user's cart or increment its quantity."""
    product = db.session.get(Product, product_id)
    if product is None:
        log_event(
            logger,
            logging.WARNING,
            "cart_add_failed",
            "Attempted to add non-existent product to cart.",
            user_id=user_id,
            product_id=product_id,
        )
        return False, "Product not found.", get_cart_summary(user_id)

    if quantity < 1:
        return False, "Quantity must be at least 1.", get_cart_summary(user_id)

    existing = CartItem.query.filter_by(user_id=user_id, product_id=product.id).first()
    new_qty = (existing.quantity + quantity) if existing else quantity

    if new_qty > product.stock_qty:
        log_event(
            logger,
            logging.WARNING,
            "cart_add_stock_limit",
            "Requested quantity exceeds available stock.",
            user_id=user_id,
            product_id=product.id,
            sku=product.sku,
            requested_qty=new_qty,
            available_stock=product.stock_qty,
        )
        return (
            False,
            f"Only {product.stock_qty} unit(s) of {product.name} are currently available.",
            get_cart_summary(user_id),
        )

    if existing:
        existing.quantity = new_qty
    else:
        db.session.add(CartItem(user_id=user_id, product_id=product.id, quantity=quantity))

    db.session.commit()
    summary = get_cart_summary(user_id, log_calculation=True)

    log_event(
        logger,
        logging.INFO,
        "cart_item_added",
        "Product added to shopping cart.",
        user_id=user_id,
        product_id=product.id,
        sku=product.sku,
        added_qty=quantity,
        new_qty=new_qty,
        cart_item_count=summary.item_count,
    )
    return True, f"Added {product.name} to your bag.", summary


def update_cart_item_quantity(
    user_id: int, product_id: int, quantity: int
) -> tuple[bool, str, CartSummary]:
    """Set the exact quantity of a cart line item, or remove if quantity is zero."""
    item = CartItem.query.filter_by(user_id=user_id, product_id=product_id).first()
    if item is None:
        return False, "Item not found in your bag.", get_cart_summary(user_id)

    if quantity <= 0:
        removed_name = item.product.name
        sku = item.product.sku
        db.session.delete(item)
        db.session.commit()
        summary = get_cart_summary(user_id, log_calculation=True)
        log_event(
            logger,
            logging.INFO,
            "cart_item_removed",
            "Item removed from shopping cart via zero quantity update.",
            user_id=user_id,
            product_id=product_id,
            sku=sku,
        )
        return True, f"Removed {removed_name} from your bag.", summary

    if quantity > item.product.stock_qty:
        return (
            False,
            f"Only {item.product.stock_qty} unit(s) available.",
            get_cart_summary(user_id),
        )

    previous_qty = item.quantity
    item.quantity = quantity
    db.session.commit()
    summary = get_cart_summary(user_id, log_calculation=True)

    log_event(
        logger,
        logging.INFO,
        "cart_item_updated",
        "Shopping cart item quantity updated.",
        user_id=user_id,
        product_id=product_id,
        sku=item.product.sku,
        previous_qty=previous_qty,
        new_qty=quantity,
        subtotal=float(summary.subtotal),
        total_amount=float(summary.total_amount),
    )
    return True, "Cart updated.", summary


def remove_cart_item(user_id: int, product_id: int) -> tuple[bool, str, CartSummary]:
    """Delete a product line from the user's cart."""
    item = CartItem.query.filter_by(user_id=user_id, product_id=product_id).first()
    if item is None:
        return False, "Item not found in your bag.", get_cart_summary(user_id)

    product_name = item.product.name
    sku = item.product.sku
    db.session.delete(item)
    db.session.commit()
    summary = get_cart_summary(user_id, log_calculation=True)

    log_event(
        logger,
        logging.INFO,
        "cart_item_removed",
        "Product removed from shopping cart.",
        user_id=user_id,
        product_id=product_id,
        sku=sku,
    )
    return True, f"Removed {product_name} from your bag.", summary


def clear_cart(user_id: int) -> None:
    """Remove all items from the user's shopping cart."""
    CartItem.query.filter_by(user_id=user_id).delete()
    db.session.commit()
    log_event(
        logger,
        logging.INFO,
        "cart_cleared",
        "Shopping cart cleared.",
        user_id=user_id,
    )
