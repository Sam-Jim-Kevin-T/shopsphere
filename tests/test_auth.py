"""Tests for user registration, login, logout, and BUG-001."""

from __future__ import annotations

from app.models import User
from app.services.auth_service import authenticate_user
from tests.conftest import login_as


def test_registration_and_login_happy_path(client, app):
    response = client.post(
        "/auth/register",
        data={
            "name": "Maya Sen",
            "email": "maya.sen@shopsphere.local",
            "password": "StrongPassword#1",
            "confirm_password": "StrongPassword#1",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Welcome to ShopSphere" in response.data

    with app.app_context():
        user = User.query.filter_by(email="maya.sen@shopsphere.local").first()
        assert user is not None
        assert user.password_hash != "StrongPassword#1"
        assert user.check_password("StrongPassword#1")

    client.post("/auth/logout", follow_redirects=True)
    login_resp = login_as(client, "maya.sen@shopsphere.local", "StrongPassword#1")
    assert login_resp.status_code == 200
    assert b"Welcome back, Maya." in login_resp.data


def test_duplicate_registration_rejected(client):
    response = client.post(
        "/auth/register",
        data={
            "name": "Priya Duplicate",
            "email": "priya.nair@shopsphere.local",
            "password": "AnotherPassword#1",
            "confirm_password": "AnotherPassword#1",
        },
        follow_redirects=True,
    )
    assert b"already exists" in response.data


def test_protected_dashboard_redirects_when_anonymous(client):
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_standard_account_succeeds_every_attempt(app):
    with app.app_context():
        for _ in range(4):
            result = authenticate_user("priya.nair@shopsphere.local", "PriyaDemo#2026")
            assert result.success is True
            assert result.user is not None


def test_wrong_password_fails(app):
    with app.app_context():
        result = authenticate_user("priya.nair@shopsphere.local", "WrongPassword")
        assert result.success is False
        assert result.user is None


def test_bug_001_intermittent_login_failure_for_demo_alex(app):
    """BUG-001: demo.alex@shopsphere.local fails on even login attempts with valid password."""
    with app.app_context():
        attempt_1 = authenticate_user("demo.alex@shopsphere.local", "AlexDemo#2026")
        attempt_2 = authenticate_user("demo.alex@shopsphere.local", "AlexDemo#2026")
        attempt_3 = authenticate_user("demo.alex@shopsphere.local", "AlexDemo#2026")
        attempt_4 = authenticate_user("demo.alex@shopsphere.local", "AlexDemo#2026")

        assert attempt_1.success is True
        assert attempt_2.success is False
        assert attempt_2.reason == "credential_verification_failed"
        assert attempt_3.success is True
        assert attempt_4.success is False
