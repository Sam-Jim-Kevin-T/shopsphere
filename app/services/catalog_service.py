"""Product catalog browsing, search, and category filtering service."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import or_

from app.logging_config import log_event
from app.models.category import Category
from app.models.product import Product

logger = logging.getLogger("shopsphere.catalog")

# Legacy category slug normalization table carried over from a catalog refactor.
# BUG-005 (intentional): "home-living" is mistakenly mapped to "accessories",
# returning Accessories items and omitting all Home & Living products.
_CATEGORY_QUERY_ALIASES: dict[str, str] = {
    "home-living": "accessories",
}


@dataclass(frozen=True)
class CatalogQueryResult:
    """Result set returned by product search/filter operations."""

    products: list[Product]
    requested_category_slug: str | None
    resolved_category_slug: str | None
    selected_category: Category | None
    search_query: str
    sort_by: str


def get_all_categories() -> list[Category]:
    """Return all categories in storefront display order."""
    return Category.query.order_by(Category.display_order.asc(), Category.name.asc()).all()


def get_featured_products(limit: int = 8) -> list[Product]:
    """Return featured products for the homepage showcase."""
    return (
        Product.query.filter_by(featured=True)
        .order_by(Product.id.asc())
        .limit(limit)
        .all()
    )


def get_product_by_slug(slug: str) -> Product | None:
    """Retrieve a single product by URL slug."""
    product = Product.query.filter_by(slug=slug).first()
    if product:
        log_event(
            logger,
            logging.INFO,
            "product_viewed",
            "Customer viewed product detail page.",
            product_id=product.id,
            sku=product.sku,
            category_slug=product.category.slug,
        )
    else:
        log_event(
            logger,
            logging.WARNING,
            "product_not_found",
            "Requested product slug does not exist.",
            slug=slug,
        )
    return product


def get_related_products(product: Product, limit: int = 4) -> list[Product]:
    """Return other products from the same category."""
    return (
        Product.query.filter(
            Product.category_id == product.category_id,
            Product.id != product.id,
        )
        .order_by(Product.featured.desc(), Product.id.asc())
        .limit(limit)
        .all()
    )


def _resolve_category_slug(raw_slug: str | None) -> str | None:
    """Normalize a requested category slug before filtering."""
    if not raw_slug:
        return None
    normalized = raw_slug.strip().lower()
    if not normalized or normalized == "all":
        return None
    return _CATEGORY_QUERY_ALIASES.get(normalized, normalized)


def search_and_filter_products(
    search_query: str = "",
    category_slug: str | None = None,
    sort_by: str = "featured",
) -> CatalogQueryResult:
    """Filter and sort catalog products by category slug and search term."""
    cleaned_query = (search_query or "").strip()
    requested_slug = (category_slug or "").strip().lower() or None
    if requested_slug == "all":
        requested_slug = None

    resolved_slug = _resolve_category_slug(requested_slug)
    selected_category = (
        Category.query.filter_by(slug=requested_slug).first() if requested_slug else None
    )

    query = Product.query.join(Category)

    if resolved_slug:
        query = query.filter(Category.slug == resolved_slug)

    if cleaned_query:
        like_term = f"%{cleaned_query}%"
        query = query.filter(
            or_(
                Product.name.ilike(like_term),
                Product.short_description.ilike(like_term),
                Product.description.ilike(like_term),
                Product.brand.ilike(like_term),
                Product.sku.ilike(like_term),
            )
        )

    sort_key = (sort_by or "featured").strip().lower()
    if sort_key == "price_asc":
        query = query.order_by(Product.price.asc(), Product.name.asc())
    elif sort_key == "price_desc":
        query = query.order_by(Product.price.desc(), Product.name.asc())
    elif sort_key == "name_asc":
        query = query.order_by(Product.name.asc())
    elif sort_key == "rating_desc":
        query = query.order_by(Product.rating.desc(), Product.review_count.desc())
    else:
        sort_key = "featured"
        query = query.order_by(Product.featured.desc(), Product.id.asc())

    products = query.all()

    log_level = logging.WARNING if (requested_slug and resolved_slug != requested_slug) else logging.INFO
    log_event(
        logger,
        log_level,
        "product_filter_applied",
        "Catalog search/filter query executed.",
        requested_category=requested_slug,
        resolved_category=resolved_slug,
        alias_applied=(requested_slug != resolved_slug),
        search_query=cleaned_query or None,
        sort_by=sort_key,
        result_count=len(products),
        returned_categories=sorted({p.category.slug for p in products}),
    )

    return CatalogQueryResult(
        products=products,
        requested_category_slug=requested_slug,
        resolved_category_slug=resolved_slug,
        selected_category=selected_category,
        search_query=cleaned_query,
        sort_by=sort_key,
    )
