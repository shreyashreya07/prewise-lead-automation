
import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.database.connection import get_db
from app.services.webhook_processor import process_webhook


@pytest.fixture
def client(monkeypatch):
    def fake_get_db():
        yield object()

    app.dependency_overrides[get_db] = fake_get_db

    def fake_process_webhook(
        db,
        lead_dict,
        source,
        event_id=None,
    ):
        return {
            "message": "Lead captured",
            "lead_id": 101,
            "source": source,
            "event_id": event_id,
            "lead": lead_dict,
        }

    monkeypatch.setattr(
        "app.api.instagram.process_webhook",
        fake_process_webhook,
    )

    monkeypatch.setattr(
        "app.api.website.process_webhook",
        fake_process_webhook,
    )

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# ---------------------------------
# Valid Instagram payload
# ---------------------------------

def test_valid_instagram_webhook(client):
    response = client.post(
        "/webhook/instagram",
        json={
            "username": "test_user",
            "email": "TEST@example.com",
            "phone": "+91 98765 43210",
            "company": "Test Company",
            "message": "I need a business website.",
            "event_id": "instagram-001",
            "extra_platform_field": "allowed",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["source"] == "instagram"
    assert data["lead"]["name"] == "test_user"
    assert data["lead"]["email"] == "test@example.com"
    assert data["event_id"] == "instagram-001"


# ---------------------------------
# Valid website payload
# ---------------------------------

def test_valid_website_webhook(client):
    response = client.post(
        "/webhook/website",
        json={
            "name": "Test Customer",
            "email": "customer@example.com",
            "phone": "9876543210",
            "company": "Example Company",
            "message": "I need an ecommerce website.",
        },
        headers={"Idempotency-Key": "website-001"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["source"] == "website"
    assert data["lead"]["name"] == "Test Customer"
    assert data["event_id"] == "website-001"


# ---------------------------------
# Missing required message
# ---------------------------------

def test_instagram_missing_message_rejected(client):
    response = client.post(
        "/webhook/instagram",
        json={"username": "test_user"},
    )

    assert response.status_code == 422


def test_website_missing_message_rejected(client):
    response = client.post(
        "/webhook/website",
        json={"name": "Test Customer"},
    )

    assert response.status_code == 422


# ---------------------------------
# Invalid email
# ---------------------------------

def test_invalid_email_rejected(client):
    response = client.post(
        "/webhook/website",
        json={
            "name": "Test Customer",
            "email": "invalid-email",
            "message": "Need a website",
        },
    )

    assert response.status_code == 422


# ---------------------------------
# Maximum field lengths
# ---------------------------------

def test_message_over_maximum_length_rejected(client):
    response = client.post(
        "/webhook/website",
        json={
            "name": "Test Customer",
            "message": "A" * 5001,
        },
    )

    assert response.status_code == 422


def test_name_over_maximum_length_rejected(client):
    response = client.post(
        "/webhook/instagram",
        json={
            "username": "A" * 121,
            "message": "Need a website",
        },
    )

    assert response.status_code == 422


def test_company_over_maximum_length_rejected(client):
    response = client.post(
        "/webhook/website",
        json={
            "name": "Test Customer",
            "company": "A" * 161,
            "message": "Need a website",
        },
    )

    assert response.status_code == 422


# ---------------------------------
# Unexpected data types
# ---------------------------------

def test_non_string_message_rejected(client):
    response = client.post(
        "/webhook/website",
        json={
            "name": "Test Customer",
            "message": 12345,
        },
    )

    assert response.status_code == 422


def test_non_string_email_rejected(client):
    response = client.post(
        "/webhook/website",
        json={
            "name": "Test Customer",
            "email": 12345,
            "message": "Need a website",
        },
    )

    assert response.status_code == 422


# ---------------------------------
# Idempotency header priority
# ---------------------------------

def test_header_idempotency_key_overrides_event_id(client):
    response = client.post(
        "/webhook/instagram",
        json={
            "username": "test_user",
            "message": "Need a website",
            "event_id": "body-event-001",
        },
        headers={"Idempotency-Key": "header-event-001"},
    )

    assert response.status_code == 200
    assert response.json()["event_id"] == "header-event-001"
