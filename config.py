"""Application configuration for ShopSphere."""

from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    """Base configuration shared across environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "shopsphere-dev-fallback-change-in-env")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/shopsphere_dev",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    # Session & CSRF
    REMEMBER_COOKIE_DURATION = timedelta(days=7)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(os.environ.get("SESSION_COOKIE_SECURE"), False)
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # Store business configuration
    CURRENCY_SYMBOL = "₹"
    CURRENCY_CODE = "INR"
    TAX_RATE = 0.08  # 8% GST simulation
    FLAT_SHIPPING_FEE = 149.00
    FREE_SHIPPING_THRESHOLD = 3000.00
    DASHBOARD_CACHE_TTL_SECONDS = 300  # 5 minutes

    # Logging
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
    LOG_DIR = Path(os.environ.get("LOG_DIR", str(BASE_DIR / "logs")))
    if not LOG_DIR.is_absolute():
        LOG_DIR = BASE_DIR / LOG_DIR


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG = _as_bool(os.environ.get("FLASK_DEBUG"), False)
    TESTING = False


class TestingConfig(BaseConfig):
    """Automated testing configuration targeting an isolated test database."""

    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/shopsphere_test",
    )
    LOG_DIR = BASE_DIR / "logs" / "tests"
    LOG_LEVEL = "INFO"


class ProductionConfig(BaseConfig):
    """Production-hardened configuration."""

    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
