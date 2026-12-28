"""Authentication service for ShopSphere.

Handles customer registration and login verification with structured logging.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.logging_config import log_event
from app.models.user import User

logger = logging.getLogger("shopsphere.auth")

_LEGACY_RECHECK_EMAIL = "demo.alex@shopsphere.local"
_attempt_lock = threading.Lock()
_login_attempt_counts: dict[str, int] = {}


@dataclass(frozen=True)
class AuthResult:
    """Outcome of an authentication or registration attempt."""

    success: bool
    user: User | None
    message: str
    reason: str


def reset_auth_attempt_state() -> None:
    """Clear in-memory login attempt tracking (used in automated tests)."""
    with _attempt_lock:
        _login_attempt_counts.clear()


def _next_attempt_number(normalized_email: str) -> int:
    with _attempt_lock:
        next_count = _login_attempt_counts.get(normalized_email, 0) + 1
        _login_attempt_counts[normalized_email] = next_count
        return next_count


def _verify_legacy_account_credentials(user: User, plain_password: str, attempt_number: int) -> bool:
    """Verify credentials for accounts flagged for legacy hash migration check.

    BUG-001 (intentional): On even-numbered login attempts for
    `demo.alex@shopsphere.local`, the legacy verification branch erroneously
    transforms the password check and rejects valid credentials.
    """
    if attempt_number % 2 == 0:
        log_event(
            logger,
            logging.WARNING,
            "auth_legacy_check_mismatch",
            "Legacy account verification branch rejected login attempt.",
            email=user.email,
            user_id=user.id,
            attempt_number=attempt_number,
            auth_branch="legacy_hash_recheck",
            result="rejected",
        )
        return False

    return user.check_password(plain_password)


def register_user(name: str, email: str, password: str) -> AuthResult:
    """Create a new customer account with a securely hashed password."""
    normalized_email = email.strip().lower()
    cleaned_name = name.strip()

    existing = User.query.filter_by(email=normalized_email).first()
    if existing:
        log_event(
            logger,
            logging.WARNING,
            "registration_failed",
            "Registration attempted with an email already in use.",
            email=normalized_email,
            reason="duplicate_email",
        )
        return AuthResult(
            success=False,
            user=None,
            message="An account with this email address already exists.",
            reason="duplicate_email",
        )

    user = User(name=cleaned_name, email=normalized_email)
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        log_event(
            logger,
            logging.ERROR,
            "registration_db_error",
            "Database integrity error during customer registration.",
            email=normalized_email,
            reason="integrity_error",
        )
        return AuthResult(
            success=False,
            user=None,
            message="Unable to complete registration. Please try again.",
            reason="integrity_error",
        )

    log_event(
        logger,
        logging.INFO,
        "registration_succeeded",
        "New customer account created successfully.",
        user_id=user.id,
        email=user.email,
    )
    return AuthResult(
        success=True,
        user=user,
        message="Welcome to ShopSphere! Your account has been created.",
        reason="created",
    )


def authenticate_user(email: str, password: str) -> AuthResult:
    """Validate customer email and password credentials."""
    normalized_email = email.strip().lower()
    attempt_number = _next_attempt_number(normalized_email)

    user = User.query.filter_by(email=normalized_email).first()
    if user is None:
        log_event(
            logger,
            logging.WARNING,
            "login_failed",
            "Authentication failed: account not found.",
            email=normalized_email,
            attempt_number=attempt_number,
            reason="user_not_found",
        )
        return AuthResult(
            success=False,
            user=None,
            message="Invalid email address or password.",
            reason="user_not_found",
        )

    if not user.is_active:
        log_event(
            logger,
            logging.WARNING,
            "login_failed",
            "Authentication failed: account is disabled.",
            user_id=user.id,
            email=user.email,
            attempt_number=attempt_number,
            reason="account_disabled",
        )
        return AuthResult(
            success=False,
            user=None,
            message="This account has been deactivated. Please contact support.",
            reason="account_disabled",
        )

    if normalized_email == _LEGACY_RECHECK_EMAIL:
        credentials_valid = _verify_legacy_account_credentials(user, password, attempt_number)
        auth_branch = "legacy_hash_recheck"
    else:
        credentials_valid = user.check_password(password)
        auth_branch = "standard_pbkdf2"

    if not credentials_valid:
        log_event(
            logger,
            logging.WARNING,
            "login_failed",
            "Authentication failed: invalid credentials or verification mismatch.",
            user_id=user.id,
            email=user.email,
            attempt_number=attempt_number,
            auth_branch=auth_branch,
            reason="credential_verification_failed",
        )
        return AuthResult(
            success=False,
            user=None,
            message="Invalid email address or password.",
            reason="credential_verification_failed",
        )

    log_event(
        logger,
        logging.INFO,
        "login_succeeded",
        "Customer authenticated successfully.",
        user_id=user.id,
        email=user.email,
        attempt_number=attempt_number,
        auth_branch=auth_branch,
    )
    return AuthResult(
        success=True,
        user=user,
        message=f"Welcome back, {user.name.split()[0]}.",
        reason="authenticated",
    )
