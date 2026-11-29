"""
Browser-based end-to-end tests for the registration and login pages.

These tests use the existing Playwright `page` and `fastapi_server` fixtures
from tests/conftest.py.
"""

from uuid import uuid4

import pytest

from app.models.user import User


PASSWORD = "SecurePass123!"


def make_user_data():
    """Return unique, valid registration data for a browser test."""
    unique_id = uuid4().hex[:10]
    return {
        "first_name": "Playwright",
        "last_name": "Tester",
        "email": f"playwright_{unique_id}@example.com",
        "username": f"pw_{unique_id}",
        "password": PASSWORD,
        "confirm_password": PASSWORD,
    }


def create_database_user(db_session):
    """Create a user through the application's registration logic."""
    user_data = make_user_data()
    user = User.register(
        db_session,
        {
            "first_name": user_data["first_name"],
            "last_name": user_data["last_name"],
            "email": user_data["email"],
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    db_session.commit()
    db_session.refresh(user)
    return user_data


def test_successful_registration(page, fastapi_server):
    """A visitor can register through the registration page."""
    user_data = make_user_data()
    page.goto(f"{fastapi_server.rstrip('/')}/register")

    page.locator("#username").fill(user_data["username"])
    page.locator("#email").fill(user_data["email"])
    page.locator("#first_name").fill(user_data["first_name"])
    page.locator("#last_name").fill(user_data["last_name"])
    page.locator("#password").fill(user_data["password"])
    page.locator("#confirm_password").fill(user_data["confirm_password"])
    page.get_by_role("button", name="Register").click()

    success_alert = page.locator("#successAlert")
    success_alert.wait_for(state="visible")
    assert "Registration successful" in success_alert.inner_text()

    # The page redirects to /login after displaying the success message.
    page.wait_for_url("**/login", timeout=7000)


def test_successful_login(page, fastapi_server, db_session):
    """A registered user can log in and reach the dashboard."""
    user_data = create_database_user(db_session)
    page.goto(f"{fastapi_server.rstrip('/')}/login")

    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill(user_data["password"])
    page.get_by_role("button", name="Sign in").click()

    success_alert = page.locator("#successAlert")
    success_alert.wait_for(state="visible")
    assert "Login successful" in success_alert.inner_text()

    page.wait_for_url("**/dashboard", timeout=7000)
    assert page.locator("#userWelcome").inner_text() == (
        f"Welcome, {user_data['username']}!"
    )
    assert page.evaluate("localStorage.getItem('access_token')")


def test_registration_rejects_short_password(page, fastapi_server):
    """The registration form displays an error for a password under 8 chars."""
    user_data = make_user_data()
    page.goto(f"{fastapi_server.rstrip('/')}/register")

    page.locator("#username").fill(user_data["username"])
    page.locator("#email").fill(user_data["email"])
    page.locator("#first_name").fill(user_data["first_name"])
    page.locator("#last_name").fill(user_data["last_name"])
    page.locator("#password").fill("Short1!")
    page.locator("#confirm_password").fill("Short1!")
    page.get_by_role("button", name="Register").click()

    error_alert = page.locator("#errorAlert")
    error_alert.wait_for(state="visible")
    assert "Password must be at least 8 characters" in error_alert.inner_text()

    # Client-side validation should prevent the registration API request.
    assert page.url.endswith("/register")


def test_login_rejects_incorrect_password(page, fastapi_server, db_session):
    """The login page displays an error when the password is incorrect."""
    user_data = create_database_user(db_session)
    page.goto(f"{fastapi_server.rstrip('/')}/login")

    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill("WrongPassword123!")
    page.get_by_role("button", name="Sign in").click()

    error_alert = page.locator("#errorAlert")
    error_alert.wait_for(state="visible")
    assert "Invalid username or password" in error_alert.inner_text()
    assert page.url.endswith("/login")