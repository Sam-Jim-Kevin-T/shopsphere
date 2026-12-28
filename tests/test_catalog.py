"""Tests for storefront catalog browsing, search, filtering, and BUG-005."""

from __future__ import annotations

from app.services.catalog_service import search_and_filter_products


def test_homepage_and_product_detail_render(client):
    home = client.get("/")
    assert home.status_code == 200
    assert b"ShopSphere" in home.data

    detail = client.get("/products/aura-wireless-headphones")
    assert detail.status_code == 200
    assert b"Aura Wireless Headphones" in detail.data


def test_search_returns_matching_products(app):
    with app.app_context():
        result = search_and_filter_products(search_query="Monarch")
        assert len(result.products) == 1
        assert result.products[0].sku == "SS-TMP-201"


def test_working_category_filters(app):
    with app.app_context():
        audio = search_and_filter_products(category_slug="audio-tech")
        assert len(audio.products) == 4
        assert all(p.category.slug == "audio-tech" for p in audio.products)

        timepieces = search_and_filter_products(category_slug="timepieces")
        assert len(timepieces.products) == 3
        assert all(p.category.slug == "timepieces" for p in timepieces.products)

        accessories = search_and_filter_products(category_slug="accessories")
        assert len(accessories.products) == 4
        assert all(p.category.slug == "accessories" for p in accessories.products)


def test_api_products_json_endpoint(client):
    response = client.get("/api/products?category=audio-tech")
    assert response.status_code == 200
    data = response.get_json()
    assert data["count"] == 4
    assert all(p["category_slug"] == "audio-tech" for p in data["products"])


def test_bug_005_home_living_filter_returns_accessories(client, app):
    """BUG-005: Filtering by 'home-living' resolves to 'accessories' instead."""
    with app.app_context():
        result = search_and_filter_products(category_slug="home-living")
        assert result.requested_category_slug == "home-living"
        assert result.resolved_category_slug == "accessories"
        assert len(result.products) > 0
        assert all(p.category.slug == "accessories" for p in result.products)
        assert not any(p.category.slug == "home-living" for p in result.products)

    api_resp = client.get("/api/products?category=home-living")
    assert api_resp.status_code == 200
    data = api_resp.get_json()
    assert all(p["category_slug"] == "accessories" for p in data["products"])
