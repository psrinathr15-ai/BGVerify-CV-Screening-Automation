import sys
from pathlib import Path

import pytest

APPLICATION_DIR = Path(__file__).resolve().parents[1] / "application"
sys.path.insert(0, str(APPLICATION_DIR))

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        yield test_client


def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_dashboard_redirects_when_logged_out(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.location


def test_invalid_login(client):
    response = client.post(
        "/login",
        data={
            "email": "invalid.user@example.com",
            "password": "wrongpassword"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Invalid" in response.data or b"invalid" in response.data


def test_hr_cannot_access_manage_users(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["user_name"] = "Test HR"
        session["user_role"] = "HR"

    response = client.get("/manage-users")

    assert response.status_code == 403