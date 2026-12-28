"""Storefront homepage, catalog browsing, and product detail routes."""

from __future__ import annotations

from flask import Blueprint, abort, jsonify, render_template, request
from sqlalchemy import text

from app.extensions import db
from app.services.catalog_service import (
    get_all_categories,
    get_featured_products,
    get_product_by_slug,
    get_related_products,
    search_and_filter_products,
)

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render the editorial ShopSphere homepage."""
    categories = get_all_categories()
    featured_products = get_featured_products(limit=8)
    return render_template(
        "index.html",
        categories=categories,
        featured_products=featured_products,
    )


@main_bp.route("/products")
def products():
    """Render the searchable and filterable product catalog."""
    search_query = request.args.get("q", "")
    category_slug = request.args.get("category", "")
    sort_by = request.args.get("sort", "featured")

    categories = get_all_categories()
    result = search_and_filter_products(
        search_query=search_query,
        category_slug=category_slug,
        sort_by=sort_by,
    )

    return render_template(
        "products/list.html",
        categories=categories,
        result=result,
    )


@main_bp.route("/api/products")
def api_products():
    """JSON endpoint returning filtered catalog products."""
    search_query = request.args.get("q", "")
    category_slug = request.args.get("category", "")
    sort_by = request.args.get("sort", "featured")

    result = search_and_filter_products(
        search_query=search_query,
        category_slug=category_slug,
        sort_by=sort_by,
    )

    return jsonify(
        {
            "requested_category": result.requested_category_slug,
            "search_query": result.search_query,
            "sort_by": result.sort_by,
            "count": len(result.products),
            "products": [
                {
                    "id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "slug": p.slug,
                    "brand": p.brand,
                    "category": p.category.name,
                    "category_slug": p.category.slug,
                    "price": float(p.price),
                    "stock_qty": p.stock_qty,
                    "image_filename": p.image_filename,
                    "rating": float(p.rating),
                }
                for p in result.products
            ],
        }
    )


@main_bp.route("/products/<slug>")
def product_detail(slug: str):
    """Render an individual product detail page."""
    product = get_product_by_slug(slug)
    if product is None:
        abort(404)
    related_products = get_related_products(product, limit=4)
    return render_template(
        "products/detail.html",
        product=product,
        related_products=related_products,
    )


@main_bp.route("/health")
def health():
    """Health check endpoint verifying application and PostgreSQL connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception:
        return jsonify({"status": "degraded", "database": "unreachable"}), 503
