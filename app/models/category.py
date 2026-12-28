"""Product category model."""

from __future__ import annotations

from app.extensions import db


class Category(db.Model):
    """Storefront product category."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)
    slug = db.Column(db.String(80), nullable=False, unique=True, index=True)
    description = db.Column(db.String(255), nullable=True)
    display_order = db.Column(db.Integer, nullable=False, default=0)

    products = db.relationship(
        "Product", back_populates="category", order_by="Product.name.asc()", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<Category slug={self.slug!r}>"
