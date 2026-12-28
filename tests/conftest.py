"""Shared pytest fixtures for ShopSphere automated tests."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app  # noqa: E402
from app.extensions import db as _db  # noqa: E402
from app.models import Category, Product, User  # noqa: E402
from app.services.auth_service import reset_auth_attempt_state  # noqa: E402
from app.services.dashboard_service import invalidate_dashboard_cache  # noqa: E402
from scripts.seed_db import seed_categories, seed_products, seed_sample_orders, seed_users  # noqa: E402


@pytest.fixture(scope="session")
def app():
    """Create the Flask application configured for isolated testing."""
    application = create_app("testing")
    override_uri = os.environ.get("TEST_DATABASE_URL")
    if override_uri:
        application.config["SQLALCHEMY_DATABASE_URI"] = override_uri

    with application.app_context():
        _db.drop_all()
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture(autouse=True)
def reset_state(app):
    """Reset database records and in-memory service caches before every test."""
    with app.app_context():
        for table in reversed(_db.metadata.sorted_tables):
            _db.session.execute(table.delete())
        _db.session.commit()

        cat_map = seed_categories()
        product_map = seed_products(cat_map)
        user_map = seed_users()
        seed_sample_orders(user_map, product_map)
        _db.session.commit()

        reset_auth_attempt_state()
        invalidate_dashboard_cache()

        yield

        _db.session.rollback()
        reset_auth_attempt_state()
        invalidate_dashboard_cache()


@pytest.fixture
def client(app):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture
def priya(app) -> User:
    with app.app_context():
        return User.query.filter_by(email="priya.nair@shopsphere.local").first()


@pytest.fixture
def alex(app) -> User:
    with app.app_context():
        return User.query.filter_by(email="demo.alex@shopsphere.local").first()


@pytest.fixture
def rohan(app) -> User:
    with app.app_context():
        return User.query.filter_by(email="rohan.k@shopsphere.local").first()


@pytest.fixture
def candle(app) -> Product:
    with app.app_context():
        return Product.query.filter_by(sku="SS-HOM-402").first()


@pytest.fixture
def speaker(app) -> Product:
    with app.app_context():
        return Product.query.filter_by(sku="SS-AUD-102").first()


@pytest.fixture
def wallet(app) -> Product:
    with app.app_context():
        return Product.query.filter_by(sku="SS-ACC-301").first()


def login_as(client, email: str, password: str):
    """Helper to sign in a user via the login endpoint."""
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )
