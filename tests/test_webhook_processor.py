import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException

from app.database.connection import Base
from app.database.models import Lead, WebhookEvent
from app.services import webhook_processor
from app.database.models import Lead, WebhookEvent, ActivityLog
from app.schemas.lead_schema import LeadQualification


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def lead_data():
    return {
        "source": "instagram",
        "name": "Test Customer",
        "email": "webhook_test@example.com",
        "phone": "9876543210",
        "company": "Test Company",
        "message": "I need a business website.",
    }


def test_repeated_event_returns_stored_response(
    db_session,
    lead_data,
    monkeypatch,
):
    calls = {"count": 0}

    def fake_build_response(db, lead_dict, source):
        calls["count"] += 1

        return {
            "message": "Lead captured",
            "lead_id": 101,
            "source": source,
        }

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        fake_build_response,
    )

    first_response = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "instagram",
        "event-001",
    )

    second_response = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "instagram",
        "event-001",
    )

    assert first_response == second_response
    assert calls["count"] == 1

    event_count = db_session.query(WebhookEvent).count()

    assert event_count == 1


def test_failed_processing_rolls_back_event(
    db_session,
    lead_data,
    monkeypatch,
):
    def failing_build_response(db, lead_dict, source):
        raise RuntimeError("Simulated processing failure")

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        failing_build_response,
    )

    with pytest.raises(HTTPException) as error:
        webhook_processor.process_webhook(
            db_session,
            lead_data,
            "instagram",
            "event-002",
        )

    assert error.value.status_code == 500

    assert db_session.query(WebhookEvent).count() == 0
    assert db_session.query(Lead).count() == 0


def test_failed_event_can_be_retried(
    db_session,
    lead_data,
    monkeypatch,
):
    def failing_build_response(db, lead_dict, source):
        raise RuntimeError("Temporary failure")

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        failing_build_response,
    )

    with pytest.raises(HTTPException):
        webhook_processor.process_webhook(
            db_session,
            lead_data,
            "instagram",
            "event-003",
        )

    def successful_build_response(db, lead_dict, source):
        return {
            "message": "Lead captured",
            "lead_id": 103,
            "source": source,
        }

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        successful_build_response,
    )

    response = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "instagram",
        "event-003",
    )

    assert response["lead_id"] == 103

    event = db_session.query(WebhookEvent).filter_by(
        source="instagram",
        event_id="event-003",
    ).first()

    assert event is not None
    assert event.status == "COMPLETED"


def test_http_exception_rolls_back_event(
    db_session,
    lead_data,
    monkeypatch,
):
    def failing_build_response(db, lead_dict, source):
        raise HTTPException(
            status_code=422,
            detail="Invalid lead data",
        )

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        failing_build_response,
    )

    with pytest.raises(HTTPException) as error:
        webhook_processor.process_webhook(
            db_session,
            lead_data,
            "instagram",
            "event-004",
        )

    assert error.value.status_code == 422

    assert db_session.query(WebhookEvent).count() == 0


def test_integrity_error_returns_conflict_and_rolls_back(
    db_session,
    lead_data,
    monkeypatch,
):
    def fake_build_response(db, lead_dict, source):
        return {
            "message": "Lead captured",
            "lead_id": 104,
            "source": source,
        }

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        fake_build_response,
    )

    def failing_commit():
        raise IntegrityError(
            "Simulated database conflict",
            {},
            Exception("Unique constraint violation"),
        )

    monkeypatch.setattr(
        db_session,
        "commit",
        failing_commit,
    )

    with pytest.raises(HTTPException) as error:
        webhook_processor.process_webhook(
            db_session,
            lead_data,
            "instagram",
            "event-005",
        )

    assert error.value.status_code == 409

    assert db_session.query(WebhookEvent).count() == 0
    assert db_session.query(Lead).count() == 0


def test_same_event_id_is_independent_across_sources(
    db_session,
    lead_data,
    monkeypatch,
):
    calls = {"count": 0}

    def fake_build_response(db, lead_dict, source):
        calls["count"] += 1

        return {
            "message": "Lead captured",
            "lead_id": 105 + calls["count"],
            "source": source,
        }

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        fake_build_response,
    )

    instagram_response = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "instagram",
        "shared-event-001",
    )

    website_response = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "website",
        "shared-event-001",
    )

    assert instagram_response["source"] == "instagram"
    assert website_response["source"] == "website"

    assert calls["count"] == 2

    assert db_session.query(WebhookEvent).count() == 2


def test_missing_event_id_processes_without_event_record(
    db_session,
    lead_data,
    monkeypatch,
):
    def fake_build_response(db, lead_dict, source):
        return {
            "message": "Lead captured",
            "lead_id": 107,
            "source": source,
        }

    monkeypatch.setattr(
        webhook_processor,
        "_build_lead_response",
        fake_build_response,
    )

    response = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "instagram",
        None,
    )

    assert response["lead_id"] == 107

    assert db_session.query(WebhookEvent).count() == 0


def test_same_email_detected_across_instagram_and_website(
    db_session,
    lead_data,
    monkeypatch,
):
    qualification = LeadQualification(
        requirement="business website",
        budget=100000,
        timeline="one month",
        decision_maker=True,
        location=None,
    )

    def fake_ai_qualifier(message):
        return qualification, {
            "provider": "test",
            "model": "test-model",
            "prompt_version": "test-v1",
            "extraction_method": "test",
            "fallback_used": False,
        }

    monkeypatch.setattr(
        webhook_processor,
        "qualify_lead_with_ai",
        fake_ai_qualifier,
    )

    first = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "instagram",
        "email-dedupe-001",
    )

    website_data = {
        **lead_data,
        "source": "website",
        "email": " WEBHOOK_TEST@EXAMPLE.COM ",
        "phone": "9999999999",
    }

    second = webhook_processor.process_webhook(
        db_session,
        website_data,
        "website",
        "email-dedupe-002",
    )

    assert first["lead_id"] == second["lead_id"]
    assert second["message"] == "Duplicate lead detected"

    assert db_session.query(Lead).count() == 1

    assert db_session.query(ActivityLog).filter_by(
        lead_id=first["lead_id"],
        action="Duplicate Lead Detected",
    ).count() == 1


def test_same_phone_detected_across_instagram_and_website(
    db_session,
    lead_data,
    monkeypatch,
):
    qualification = LeadQualification(
        requirement="business website",
        budget=100000,
        timeline="one month",
        decision_maker=True,
        location=None,
    )

    def fake_ai_qualifier(message):
        return qualification, {
            "provider": "test",
            "model": "test-model",
            "prompt_version": "test-v1",
            "extraction_method": "test",
            "fallback_used": False,
        }

    monkeypatch.setattr(
        webhook_processor,
        "qualify_lead_with_ai",
        fake_ai_qualifier,
    )

    first = webhook_processor.process_webhook(
        db_session,
        lead_data,
        "instagram",
        "phone-dedupe-001",
    )

    website_data = {
        **lead_data,
        "source": "website",
        "email": None,
        "phone": "9876543210",
    }

    second = webhook_processor.process_webhook(
        db_session,
        website_data,
        "website",
        "phone-dedupe-002",
    )

    assert first["lead_id"] == second["lead_id"]
    assert second["message"] == "Duplicate lead detected"

    assert db_session.query(Lead).count() == 1


def test_email_normalization_handles_case_and_whitespace():
    from app.services.normalizer import normalize_email

    assert normalize_email(" CUSTOMER@gmail.com ") == "customer@gmail.com"
    assert normalize_email("Customer@Gmail.com") == "customer@gmail.com"
    assert normalize_email("  ") is None


def test_phone_normalization_handles_formatting():
    from app.services.normalizer import normalize_phone

    assert normalize_phone("98765 43210") == "9876543210"
    assert normalize_phone("+91 98765-43210") == "+919876543210"
    assert normalize_phone("  ") is None
