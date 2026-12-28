"""User registration, login, and logout routes."""

from __future__ import annotations

import logging
from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.forms.auth_forms import LoginForm, RegisterForm
from app.logging_config import log_event
from app.services.auth_service import authenticate_user, register_user

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
logger = logging.getLogger("shopsphere.auth")


def _safe_next_url(next_page: str | None) -> str | None:
    if not next_page:
        return None
    parts = urlsplit(next_page)
    if parts.scheme or parts.netloc:
        return None
    if not next_page.startswith("/"):
        return None
    return next_page


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new customer account."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        result = register_user(
            name=form.name.data or "",
            email=form.email.data or "",
            password=form.password.data or "",
        )
        if result.success and result.user is not None:
            login_user(result.user)
            flash(result.message, "success")
            return redirect(url_for("dashboard.index"))
        flash(result.message, "danger")

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing customer."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        result = authenticate_user(
            email=form.email.data or "",
            password=form.password.data or "",
        )
        if result.success and result.user is not None:
            login_user(result.user, remember=bool(form.remember_me.data))
            flash(result.message, "success")
            next_url = _safe_next_url(request.args.get("next"))
            return redirect(next_url or url_for("dashboard.index"))
        flash(result.message, "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Sign out the current user."""
    user_id = current_user.id
    logout_user()
    log_event(
        logger,
        logging.INFO,
        "logout_succeeded",
        "Customer signed out.",
        user_id=user_id,
    )
    flash("You have been signed out safely.", "info")
    return redirect(url_for("main.index"))
