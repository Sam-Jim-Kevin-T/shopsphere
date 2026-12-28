"""Authentication and profile management forms."""

from __future__ import annotations

from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, Optional, Regexp

_EMAIL_FORMAT = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterForm(FlaskForm):
    """Customer registration form."""

    name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Please enter your full name."),
            Length(min=2, max=120, message="Name must be between 2 and 120 characters."),
        ],
    )
    email = StringField(
        "Email Address",
        validators=[
            DataRequired(message="Please enter your email address."),
            Regexp(_EMAIL_FORMAT, message="Please enter a valid email address."),
            Length(max=255),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Please create a password."),
            Length(min=8, max=128, message="Password must be at least 8 characters long."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(message="Please confirm your password."),
            EqualTo("password", message="Passwords must match."),
        ],
    )
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    """Customer login form."""

    email = StringField(
        "Email Address",
        validators=[
            DataRequired(message="Please enter your email address."),
            Regexp(_EMAIL_FORMAT, message="Please enter a valid email address."),
            Length(max=255),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Please enter your password.")],
    )
    remember_me = BooleanField("Keep me signed in")
    submit = SubmitField("Sign In")


class ProfileForm(FlaskForm):
    """Customer profile update form."""

    name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Please enter your full name."),
            Length(min=2, max=120),
        ],
    )
    phone = StringField(
        "Phone Number",
        validators=[Optional(), Length(max=30)],
    )
    address = TextAreaField(
        "Default Delivery Address",
        validators=[Optional(), Length(max=500)],
    )
    city = StringField(
        "City",
        validators=[Optional(), Length(max=100)],
    )
    postal_code = StringField(
        "Postal Code",
        validators=[Optional(), Length(max=20)],
    )
    submit = SubmitField("Save Changes")
