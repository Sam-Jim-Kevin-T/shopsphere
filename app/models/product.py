"""Product catalog model."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import CheckConstraint

from app.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Product(db.Model):
    """Retail product item in ShopSphere."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
        CheckConstraint("stock_qty >= 0", name="ck_products_stock_non_negative"),
    )

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(40), nullable=False, unique=True, index=True)
    name = db.Column(db.String(160), nullable=False, index=True)
    slug = db.Column(db.String(180), nullable=False, unique=True, index=True)
    brand = db.Column(db.String(80), nullable=False, default="ShopSphere Studio")
    short_description = db.Column(db.String(240), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock_qty = db.Column(db.Integer, nullable=False, default=20)
    image_filename = db.Column(db.String(255), nullable=False)
    featured = db.Column(db.Boolean, nullable=False, default=False)
    rating = db.Column(db.Numeric(2, 1), nullable=False, default=Decimal("4.6"))
    review_count = db.Column(db.Integer, nullable=False, default=18)
    material = db.Column(db.String(120), nullable=True)
    dimensions = db.Column(db.String(120), nullable=True)
    warranty = db.Column(db.String(120), nullable=True, default="1-year limited warranty")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    category = db.relationship("Category", back_populates="products")

    cart_items = db.relationship("CartItem", back_populates="product", cascade="all, delete-orphan")
    order_items = db.relationship("OrderItem", back_populates="product")

    @property
    def in_stock(self) -> bool:
        return self.stock_qty > 0

    def __repr__(self) -> str:
        return f"<Product sku={self.sku!r} name={self.name!r}>"
