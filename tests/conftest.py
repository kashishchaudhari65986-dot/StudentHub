"""Shared pytest fixtures for isolated StudentHub API tests."""
import os

# Configure an in-memory database before importing the application module.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["STUDENTHUB_ENV"] = "testing"
os.environ["STUDENTHUB_SECRET_KEY"] = "pytest-only-secret-key"

import pytest  # noqa: E402

from app import User, app, db  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402


@pytest.fixture()
def client():
    app.config.update(TESTING=True)
    with app.app_context():
        db.drop_all()
        db.create_all()
        user = User(
            name="Test Student",
            email="student@example.test",
            password=generate_password_hash("test-password"),
        )
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    test_client = app.test_client()
    with test_client.session_transaction() as session:
        session["user_id"] = user_id
        session["_csrf_token"] = "pytest-csrf-token"

    yield test_client

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def csrf_headers():
    return {"X-CSRFToken": "pytest-csrf-token"}
